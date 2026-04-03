CREATE DATABASE nexpay_db;
USE nexpay_db;
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE,
    user_pass VARCHAR(255),
    phone VARCHAR(15) UNIQUE NOT NULL,
    bank_name VARCHAR(50),
    account_no VARCHAR(20) UNIQUE,
    aadhaar_no VARCHAR(12) UNIQUE,
    atm_card_no VARCHAR(16) UNIQUE,
    upi_id VARCHAR(50) UNIQUE,
    balance DECIMAL(10, 2) DEFAULT 500.00,
    user_type VARCHAR(20) DEFAULT 'Personal'
);
INSERT INTO users (phone, bank_name, account_no, aadhaar_no, atm_card_no, upi_id, balance)
VALUES ('9119484123', 'SBI', '1122334455', '123456789012', '5555444433332222', 'aasifa@sbi', 1000.00);
INSERT INTO users (phone, bank_name, account_no, aadhaar_no, atm_card_no, upi_id, balance)
VALUES ('9004466880', 'SBI Bank', '9988776655', '987654321098', '1111222233334444', 'ashab@sbi', 500.00);
INSERT INTO users (phone, bank_name, account_no, aadhaar_no, atm_card_no, upi_id, balance)
VALUES ('9876543210', 'HDFC', '5544667788', '112233445566', '8888777766665555', 'test@hdfc', 100.00);
INSERT INTO users (phone, bank_name, account_no, aadhaar_no, atm_card_no, upi_id, balance)
VALUES ('8888888888', 'ICICI', '2233445566', '444455556666', '999988887777', 'user@icici', 700.00);
INSERT INTO users (phone, bank_name, account_no, aadhaar_no, atm_card_no, upi_id, balance)
VALUES ('7777777777', 'Bank of Baroda', '3344556677', '777788889999', '111100001111', 'user@bob', 1200.00);
SELECT * FROM users;
ALTER TABLE users ADD COLUMN upi_pin VARCHAR(6);
ALTER TABLE users ADD COLUMN upi_pin VARCHAR(6);
ALTER TABLE users ADD COLUMN pass VARCHAR(20);
UPDATE users SET pass = '1111' WHERE phone = '9119484123';
UPDATE users SET pass = '2222' WHERE phone = '9004466880';
UPDATE users SET pass = '3333' WHERE phone = '9876543210';
UPDATE users SET pass = '4444' WHERE phone = '8888888888';
UPDATE users SET pass = '5555' WHERE phone = '7777777777';
UPDATE users SET upi_pin = '112233' WHERE phone = '9004466880';
UPDATE users SET upi_pin = '123123' WHERE phone = '9876543210';
UPDATE users SET upi_pin = '456456' WHERE phone = '8888888888';
UPDATE users SET upi_pin = '123456' WHERE phone = '7777777777';
UPDATE users SET bank_name = 'SBI' WHERE phone = '9004466880';
ALTER TABLE users ADD COLUMN account_holder_name VARCHAR(255);
UPDATE users SET account_holder_name = 'Shaikh Aasifa Noor' WHERE phone = '9119484123';
UPDATE users SET account_holder_name = 'Ashab alam' WHERE phone = '9004466880';
UPDATE users SET account_holder_name = 'Saba Shaikh' WHERE phone = '9876543210';
UPDATE users SET account_holder_name = 'Noori shah' WHERE phone = '8888888888';
UPDATE users SET account_holder_name = 'Jyoti Mourya' WHERE phone = '7777777777';
CREATE TABLE messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    content TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    content TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE users ADD COLUMN is_frozen TINYINT(1) DEFAULT 0;
DESCRIBE users;
USE nexpay_db;

CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    sender_name VARCHAR(255),
    receiver_name VARCHAR(255),
    bank_name VARCHAR(255),
    amount DECIMAL(10, 2),
    transaction_type ENUM('Debit', 'Credit'),
    date_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE transactions ADD COLUMN status VARCHAR(20) DEFAULT 'Success';
ALTER TABLE users ADD COLUMN login_count INT DEFAULT 0;
ALTER TABLE users ADD COLUMN last_login VARCHAR(50);
SET SQL_SAFE_UPDATES = 0;
UPDATE users SET last_login = NULL;
ALTER TABLE users MODIFY COLUMN last_login DATETIME;
ALTER TABLE users ADD COLUMN last_logout DATETIME;
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    message TEXT,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
UPDATE users SET last_login = NULL, last_logout = NULL;
ALTER TABLE users 
ADD COLUMN email VARCHAR(100) AFTER phone;
SELECT * FROM users;
DELETE FROM users WHERE id = 33;
CREATE TABLE contact_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE product_qrs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    item_name VARCHAR(100),
    item_price DECIMAL(10, 2),
    qr_filename VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES users(id)
);