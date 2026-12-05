USE bookstore;
INSERT IGNORE INTO users(username,email,password_hash,role) VALUES
('alice','alice@example.com','$2a$12$SningXEWtGmF9QZbLmEdfOXtgMx8uUph.YaEd/P8biLMf5fczPzzu','CUSTOMER'),
('bob','bob@example.com','$2a$12$SningXEWtGmF9QZbLmEdfOXtgMx8uUph.YaEd/P8biLMf5fczPzzu','CUSTOMER'),
('manager','manager@example.com','$2a$12$x3uteV3UUu/LAExz6ig9ze.oYK.pMNs94b63qmwTblANskTXl4aPu','MANAGER');
