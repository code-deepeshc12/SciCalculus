import ast
import math
import os
import operator
from functools import wraps

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from mysql.connector import Error as MySQLError

load_dotenv()


class CalculatorError(ValueError):
    """Raised when an expression is invalid or outside the calculator's limits."""


def _finite_number(value):
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise CalculatorError("The result is outside the supported numeric range.") from exc
    if not math.isfinite(number):
        raise CalculatorError("The result is outside the supported numeric range.")
    return number


def calculate_expression(expression, angle_mode):
    if not isinstance(expression, str) or not expression.strip():
        raise CalculatorError("Enter an expression to calculate.")
    if len(expression) > 300:
        raise CalculatorError("Expressions must be 300 characters or fewer.")
    if angle_mode not in ("deg", "rad"):
        raise CalculatorError("Choose degrees or radians.")

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise CalculatorError("Check the expression and try again.") from exc

    if sum(1 for _ in ast.walk(tree)) > 100:
        raise CalculatorError("This expression is too complex.")

    def trig(function):
        if angle_mode == "deg":
            return lambda value: function(math.radians(value))
        return function

    def inverse_trig(function):
        if angle_mode == "deg":
            return lambda value: math.degrees(function(value))
        return function

    def factorial(value):
        if value < 0 or not value.is_integer() or value > 170:
            raise CalculatorError("Factorial requires a whole number from 0 to 170.")
        return math.factorial(int(value))

    def logarithm(value, base=None):
        return math.log10(value) if base is None else math.log(value, base)

    functions = {
        "sin": trig(math.sin),
        "cos": trig(math.cos),
        "tan": trig(math.tan),
        "asin": inverse_trig(math.asin),
        "acos": inverse_trig(math.acos),
        "atan": inverse_trig(math.atan),
        "sqrt": math.sqrt,
        "ln": math.log,
        "log": logarithm,
        "log10": math.log10,
        "factorial": factorial,
        "abs": abs,
        "exp": math.exp,
        "floor": math.floor,
        "ceil": math.ceil,
    }
    binary_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
    }
    unary_operators = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    def evaluate(node, depth=0):
        if depth > 30:
            raise CalculatorError("This expression is too deeply nested.")
        if isinstance(node, ast.Expression):
            return evaluate(node.body, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return _finite_number(node.value)
        if isinstance(node, ast.Name) and node.id in ("pi", "e"):
            return math.pi if node.id == "pi" else math.e
        if isinstance(node, ast.BinOp):
            left = evaluate(node.left, depth + 1)
            right = evaluate(node.right, depth + 1)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 1000:
                    raise CalculatorError("Powers must have an exponent between -1000 and 1000.")
                return _finite_number(operator.pow(left, right))
            operation = binary_operators.get(type(node.op))
            if operation is None:
                raise CalculatorError("That operator is not supported.")
            return _finite_number(operation(left, right))
        if isinstance(node, ast.UnaryOp):
            operation = unary_operators.get(type(node.op))
            if operation is None:
                raise CalculatorError("That operator is not supported.")
            return _finite_number(operation(evaluate(node.operand, depth + 1)))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = functions.get(node.func.id)
            if function is None or node.keywords or not 1 <= len(node.args) <= 2:
                raise CalculatorError("That function is not supported.")
            if len(node.args) == 2 and node.func.id != "log":
                raise CalculatorError("Only logarithms accept two arguments.")
            arguments = [evaluate(argument, depth + 1) for argument in node.args]
            return _finite_number(function(*arguments))
        raise CalculatorError("That expression contains unsupported syntax.")

    try:
        return evaluate(tree)
    except CalculatorError:
        raise
    except (ArithmeticError, OverflowError, TypeError, ValueError) as exc:
        raise CalculatorError("The expression has no valid real-number result.") from exc


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "scientific_calculator"),
        connection_timeout=5,
    )


def init_db():
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS calculation_history (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                expression VARCHAR(300) NOT NULL,
                result VARCHAR(64) NOT NULL,
                angle_mode ENUM('deg', 'rad') NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )
        connection.commit()
        cursor.close()
    finally:
        connection.close()


def database_endpoint(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        try:
            return handler(*args, **kwargs)
        except MySQLError:
            return jsonify(error="The history database is unavailable. Check your MySQL settings."), 503

    return wrapped


def create_app():
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/calculate")
    @database_endpoint
    def calculate():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Send a JSON object with an expression and angle mode."), 400

        expression = data.get("expression")
        angle_mode = data.get("angle_mode", "deg")
        try:
            result = calculate_expression(expression, angle_mode)
        except CalculatorError as exc:
            return jsonify(error=str(exc)), 400

        result_text = format(result, ".15g")
        connection = get_db_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO calculation_history (expression, result, angle_mode)
                VALUES (%s, %s, %s)
                """,
                (expression.strip(), result_text, angle_mode),
            )
            calculation_id = cursor.lastrowid
            connection.commit()
            return jsonify(
                id=calculation_id,
                expression=expression.strip(),
                result=result_text,
                angle_mode=angle_mode,
            )
        finally:
            connection.close()

    @app.get("/api/history")
    @database_endpoint
    def history():
        connection = get_db_connection()
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT id, expression, result, angle_mode, created_at
                FROM calculation_history
                ORDER BY created_at DESC, id DESC
                LIMIT 100
                """
            )
            rows = cursor.fetchall()
            for row in rows:
                row["created_at"] = row["created_at"].isoformat(timespec="seconds")
            return jsonify(history=rows)
        finally:
            connection.close()

    @app.delete("/api/history/<int:calculation_id>")
    @database_endpoint
    def delete_history_item(calculation_id):
        connection = get_db_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("DELETE FROM calculation_history WHERE id = %s", (calculation_id,))
            deleted = cursor.rowcount > 0
            connection.commit()
            if not deleted:
                return jsonify(error="That history item was not found."), 404
            return jsonify(deleted=True)
        finally:
            connection.close()

    @app.delete("/api/history")
    @database_endpoint
    def clear_history():
        connection = get_db_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("DELETE FROM calculation_history")
            connection.commit()
            return jsonify(deleted=True)
        finally:
            connection.close()

    return app


app = create_app()


if __name__ == "__main__":
    try:
        init_db()
    except MySQLError as exc:
        raise SystemExit(
            "Could not connect to MySQL. Create the database and check the credentials in your .env file."
        ) from exc
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
