USE bookstore;
UPDATE users SET password_hash=REPLACE(password_hash, '$2b$', '$2a$');
