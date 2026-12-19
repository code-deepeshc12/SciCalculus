CREATE DATABASE IF NOT EXISTS scientific_calculator
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE scientific_calculator;

CREATE TABLE IF NOT EXISTS calculation_history (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  expression VARCHAR(300) NOT NULL,
  result VARCHAR(64) NOT NULL,
  angle_mode ENUM('deg', 'rad') NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
