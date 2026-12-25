-- Zippto Night Owl Analytics
-- MySQL 8.0+
-- Import the processed file: data/processed/order_level_margin_corrected.csv
-- In MySQL Workbench, use Table Data Import Wizard and map columns to this table.
-- This table intentionally keeps the original mixed-format created_at as VARCHAR;
-- use created_at_ist for time-based analysis.

CREATE DATABASE IF NOT EXISTS zippto_night_owl;
USE zippto_night_owl;

DROP TABLE IF EXISTS order_margin;

CREATE TABLE order_margin (
    order_id VARCHAR(32) NOT NULL,
    customer_id VARCHAR(32),
    store_id VARCHAR(32),
    rider_id VARCHAR(32),
    city VARCHAR(40),
    created_at VARCHAR(40),
    source_system VARCHAR(80),
    status VARCHAR(20),
    gmv DECIMAL(12,2),
    discount DECIMAL(12,2),
    delivery_fee DECIMAL(12,2),
    promo_code VARCHAR(80),
    promised_minutes INT,
    delivered_minutes DECIMAL(10,2),
    is_test TINYINT(1),
    created_at_ist DATETIME,
    order_date DATE,
    order_hour TINYINT,
    week VARCHAR(20),
    hour_band VARCHAR(30),
    is_refund TINYINT(1),
    is_delivered TINYINT(1),
    is_cancelled TINYINT(1),
    night_enabled TINYINT(1),
    hour TINYINT,
    rider_cost_per_order DECIMAL(12,2),
    net_revenue DECIMAL(12,2),
    rider_cost DECIMAL(12,2),
    packaging_cost DECIMAL(12,2),
    is_night_order TINYINT(1),
    store_night_key VARCHAR(100),
    store_cost DECIMAL(12,2),
    contribution_margin DECIMAL(12,2),
    contribution_margin_pct DECIMAL(12,6),
    PRIMARY KEY (order_id),
    INDEX idx_margin_city_hour (city, order_hour),
    INDEX idx_margin_customer (customer_id),
    INDEX idx_margin_status (status),
    INDEX idx_margin_created (created_at_ist)
);

-- Optional supporting tables for experiment and reference data.
DROP TABLE IF EXISTS experiment_assignment;
CREATE TABLE experiment_assignment (
    customer_id VARCHAR(32) PRIMARY KEY,
    experiment_group VARCHAR(30) NOT NULL,
    assigned_at DATETIME NOT NULL,
    INDEX idx_assignment_group (experiment_group)
);

DROP TABLE IF EXISTS customers;
CREATE TABLE customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    city VARCHAR(40),
    signup_date DATE
);

DROP TABLE IF EXISTS stores;
CREATE TABLE stores (
    store_id VARCHAR(32) PRIMARY KEY,
    city VARCHAR(40),
    night_enabled TINYINT(1)
);

DROP TABLE IF EXISTS rider_cost_by_hour;
CREATE TABLE rider_cost_by_hour (
    hour TINYINT PRIMARY KEY,
    rider_cost_per_order DECIMAL(12,2) NOT NULL
);

-- After importing, run this quick validation:
SELECT COUNT(*) AS imported_rows,
       COUNT(DISTINCT order_id) AS unique_order_ids,
       SUM(status = 'DELIVERED') AS delivered_rows,
       SUM(status = 'REFUNDED') AS refund_rows,
       SUM(status = 'CANCELLED') AS cancelled_rows
FROM order_margin;
