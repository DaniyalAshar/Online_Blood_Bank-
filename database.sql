-- LifeDrop database schema for fresh installations.
-- For an existing installation, run server.py: ensure_schema() performs additive, non-destructive migrations.
CREATE DATABASE IF NOT EXISTS blood_bank;
USE blood_bank;

CREATE TABLE IF NOT EXISTS users (
 id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL, email VARCHAR(255) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL, phone VARCHAR(20) NULL, blood_group VARCHAR(3) NULL, city VARCHAR(100) NULL,
 role ENUM('user','admin') NOT NULL DEFAULT 'user', is_active TINYINT(1) NOT NULL DEFAULT 1,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS donors (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NULL, name VARCHAR(100) NOT NULL, phone VARCHAR(20) NOT NULL,
 city VARCHAR(100) NOT NULL, blood_group VARCHAR(3) NOT NULL, contact_public TINYINT(1) NOT NULL DEFAULT 0,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, INDEX idx_donor_search (blood_group,city)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS blood_requests (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NULL, patient_name VARCHAR(100) NOT NULL, phone VARCHAR(20) NOT NULL,
 city VARCHAR(100) NOT NULL, blood_group VARCHAR(3) NOT NULL, units INT NOT NULL DEFAULT 1,
 status ENUM('Pending','Contacted','Fulfilled') NOT NULL DEFAULT 'Pending',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, INDEX idx_request_search (blood_group,city)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sessions (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, token_hash CHAR(64) NOT NULL UNIQUE,
 expires_at DATETIME NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, INDEX idx_sessions_user(user_id),
 CONSTRAINT fk_sessions_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS donations (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, donation_date DATE NOT NULL, blood_group VARCHAR(3) NOT NULL,
 units INT NOT NULL DEFAULT 1, location VARCHAR(255) NULL, notes TEXT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 INDEX idx_donations_user_date(user_id,donation_date),
 CONSTRAINT fk_donations_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS received_blood (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, received_date DATE NOT NULL, blood_group VARCHAR(3) NOT NULL,
 units INT NOT NULL DEFAULT 1, hospital VARCHAR(255) NULL, notes TEXT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 INDEX idx_received_user_date(user_id,received_date),
 CONSTRAINT fk_received_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
