-- Optional manual schema (the API also runs CREATE TABLE on startup via api.db.init_db).
-- Create database first in phpMyAdmin or CLI, then:

CREATE DATABASE IF NOT EXISTS lung_ct
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lung_ct;

CREATE TABLE IF NOT EXISTS users (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(200) NOT NULL DEFAULT '',
    role VARCHAR(32) NOT NULL DEFAULT 'clinician',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS predictions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id INT UNSIGNED NOT NULL,
    filename VARCHAR(512) NOT NULL,
    label VARCHAR(64) NOT NULL,
    probability_cancer DOUBLE NOT NULL,
    patient_name VARCHAR(200) NOT NULL DEFAULT '',
    patient_mrn VARCHAR(120) NOT NULL DEFAULT '',
    patient_dob VARCHAR(32) NOT NULL DEFAULT '',
    cancer_subtype VARCHAR(128) NULL,
    subtype_causes TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_predictions_user (user_id),
    CONSTRAINT fk_predictions_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
