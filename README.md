# SciCalculus

SciCalculus is a responsive scientific calculator web app built with Python, Flask, MySQL, HTML, Tailwind CSS, and vanilla JavaScript. It supports common scientific functions, keyboard input, persistent calculation history, and light and dark themes.

The interface is a single HTML template at `templates/index.html`. Tailwind is loaded by its Play CDN, while the app's custom CSS and JavaScript are embedded in that same HTML file; there is no separate CSS file.

## Features

- **Scientific calculations:** arithmetic, parentheses, powers, remainders, constants, and common math functions.
- **Degree and radian modes:** applies to trigonometric and inverse-trigonometric functions.
- **Clear controls:** **C** clears the current expression and displayed result but keeps the last answer available as `Ans`. **AC** also clears the answer memory.
- **Calculation history:** stores calculations in MySQL, displays up to the latest 100, and supports deleting one item or clearing all saved history.
- **Keyboard support:** type numbers and operators, use Enter to calculate, Backspace to remove a character, and Escape to clear all.
- **Themes:** switch between dark and light mode. The choice is saved in browser local storage.
- **Responsive layout:** adapts to mobile and desktop screens and provides touch-sized calculator buttons.
- **Restricted expression evaluation:** expressions are parsed using a Python abstract syntax tree and an explicit allowlist; they are not run with `eval`.

## Technology

- **Backend:** Python 3.10+, Flask
- **Database:** MySQL 8+
- **Frontend:** HTML, Tailwind CSS Play CDN, vanilla JavaScript

## Project structure

```text
Scientific Calculator/
├── app.py                  # Flask app, calculator, and JSON API
├── schema.sql              # Database and history table setup
├── requirements.txt        # Python dependencies
├── .env.example            # MySQL and app configuration template
├── .gitignore              # Excludes local configuration and Python artifacts
└── templates/
    └── index.html          # App UI, embedded CSS, and JavaScript
```

## Requirements

- Windows, macOS, or Linux
- Python 3.10 or newer
- MySQL 8 or newer, running locally or reachable from your machine
- Internet access to load Tailwind's Play CDN styles

## Setup on Windows

Open PowerShell in the project directory:

```powershell
cd "$env:USERPROFILE\Desktop\Scientific Calculator"
```

### 1. Create a virtual environment and install dependencies

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell prevents activation due to its execution policy, either use a permitted policy for your account or run the commands without activating:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Create the database

Start the MySQL server. Then, using a MySQL account with permission to create databases, run:

```powershell
Get-Content .\schema.sql | mysql -u root -p
```

Enter the MySQL password when prompted. This creates the `scientific_calculator` database and its `calculation_history` table. The app creates the table on startup as well, but the database itself must already exist.

### 3. Configure the app

Create a local `.env` file and edit it with your MySQL connection details:

```powershell
Copy-Item .env.example .env
notepad .env
```

Example configuration:

```dotenv
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=scientific_calculator
PORT=5000
```

Use the username and password for your own MySQL installation. For regular use, prefer a dedicated database user with only the permissions the app needs instead of using the MySQL root account. Never commit or publish `.env`; it is excluded by `.gitignore`.

### 4. Run SciCalculus

```powershell
py app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser. Keep the terminal open while using the app. Press `Ctrl+C` in the terminal to stop it.

To use a different local port, change `PORT` in `.env`.

## Using the calculator

- Click the on-screen buttons or type an expression with the keyboard.
- Press **Calculate** or Enter to calculate and save the result to history.
- Select **DEG** or **RAD** to choose the angle unit for trig functions.
- Use `Ans` to insert the last result into a new expression.
- Press **C** to clear the current expression and result while preserving `Ans`.
- Press **AC** to clear the expression, result, and `Ans`.
- Press Escape as a keyboard shortcut for **AC**.
- Click a history entry to load its expression and result. Use its trash button to delete just that entry, or select **Clear all** to remove all history.
- Use the sun/moon button in the header to change the theme. The theme preference is stored in this browser, not in MySQL.

### Supported expressions

The calculator accepts:

- Operators: `+`, `-`, `*`, `/`, `%`, and `**` (power)
- Parentheses, decimal numbers, and unary plus or minus
- Constants: `pi` and `e`
- Trigonometry: `sin`, `cos`, `tan`, `asin`, `acos`, and `atan`
- Other functions: `sqrt`, `ln`, `log`, `log10`, `factorial`, `abs`, `exp`, `floor`, and `ceil`

Examples:

```text
sqrt(81)
sin(30)                 # 0.5 in DEG mode
sin(pi/2)               # 1 in RAD mode
log(100)                # base-10 logarithm
log(8, 2)                # logarithm with an explicit base
factorial(5)
2**8 + 3
```

Factorial accepts whole numbers from 0 to 170. Expressions are limited to 300 characters and 100 syntax-tree nodes. Complex-number results and implicit multiplication (for example `2pi`) are not supported; write `2*pi`.

## HTTP API

The Flask app serves the UI at `/` and provides a JSON API for calculations and history.

### Calculate and save a result

`POST /api/calculate`

Request:

```json
{
  "expression": "sin(30)",
  "angle_mode": "deg"
}
```

Successful response:

```json
{
  "id": 1,
  "expression": "sin(30)",
  "result": "0.5",
  "angle_mode": "deg"
}
```

`angle_mode` must be `deg` or `rad`. Invalid expressions return HTTP 400 with a JSON `error` message. Database connection failures return HTTP 503.

### Read recent history

`GET /api/history`

Returns an object with a `history` array ordered newest-first. The endpoint returns at most 100 records. Each record contains `id`, `expression`, `result`, `angle_mode`, and `created_at`.

### Delete history

- `DELETE /api/history/<id>` deletes one calculation by its numeric ID.
- `DELETE /api/history` deletes all saved calculations.

Both successful delete requests return `{"deleted": true}`. Deleting a missing item returns HTTP 404.

## Database

`schema.sql` creates the `scientific_calculator` database and the `calculation_history` table. The table stores the expression, formatted result, angle mode, and creation timestamp for each calculation. IDs are generated by MySQL.

The web app stores history in the configured MySQL database. The light/dark theme preference and temporary calculator state are held in the browser, not in the database.

## Configuration reference

| Variable | Default | Description |
| --- | --- | --- |
| `MYSQL_HOST` | `127.0.0.1` | MySQL server host |
| `MYSQL_PORT` | `3306` | MySQL server port |
| `MYSQL_USER` | `root` | MySQL account used by the app |
| `MYSQL_PASSWORD` | empty | Password for that account |
| `MYSQL_DATABASE` | `scientific_calculator` | Database name |
| `PORT` | `5000` | Local Flask server port |

Set these values in `.env`; do not put real passwords in source files or commit history.

## Troubleshooting

### MySQL connection error at startup

- Confirm the MySQL service is running and reachable at `MYSQL_HOST` and `MYSQL_PORT`.
- Confirm the database from `MYSQL_DATABASE` exists.
- Check the credentials in `.env`. The app reads `.env` when it starts; restart the app after changing it.
- If the database does not exist, run the schema setup command above.

### `mysql` is not recognized in PowerShell

Install MySQL Server and its command-line client, or run `schema.sql` using a MySQL GUI such as MySQL Workbench. Ensure the client is available on your `PATH` if you want to use the PowerShell command.

### The page has no Tailwind styling

The page uses Tailwind's Play CDN. Check that the browser has internet access and that a network policy or browser extension is not blocking `cdn.tailwindcss.com`.

### Port already in use

Set `PORT` in `.env` to an available port and open the matching `http://127.0.0.1:<port>` URL.

## Security and deployment notes

- `.env` contains local secrets and must remain untracked. `.env.example` contains placeholders only.
- The calculator parser allows a restricted set of Python syntax and functions; do not replace it with `eval`.
- Database statements use parameterized values.
- The development server binds to `127.0.0.1` and runs with debug mode disabled. The app has no user authentication and is intended for local use.
- Do not expose this app directly to the public internet as-is. A production deployment needs an appropriately configured WSGI server, authentication and authorization for history, HTTPS, secure secret management, and request protections such as CSRF controls and rate limiting.
- Tailwind Play CDN is intended for development. For a production deployment, follow Tailwind's recommended build process and serve generated assets appropriately.

## License

No license has been specified for this project yet.
