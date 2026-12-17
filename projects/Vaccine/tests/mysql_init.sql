-- Datos del laboratorio MySQL/MariaDB para Vaccine.
CREATE DATABASE IF NOT EXISTS vulnlab;
USE vulnlab;

DROP TABLE IF EXISTS users;
CREATE TABLE users (
    id INT PRIMARY KEY,
    name VARCHAR(64),
    email VARCHAR(128)
);
INSERT INTO users VALUES
    (1, 'alice', 'alice@example.test'),
    (2, 'bob',   'bob@example.test'),
    (3, 'carol', 'carol@example.test');

DROP TABLE IF EXISTS secrets;
CREATE TABLE secrets (
    id INT PRIMARY KEY,
    label VARCHAR(64),
    value VARCHAR(128)
);
INSERT INTO secrets VALUES
    (1, 'flag',    'flag{mysql_lab_ok}'),
    (2, 'api_key', 'sk-test-42');
