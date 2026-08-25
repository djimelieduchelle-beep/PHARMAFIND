-- Optional MySQL database setup for phpMyAdmin.
CREATE DATABASE IF NOT EXISTS pharmafind
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- The Flask application creates its tables automatically.
-- After creating the database, set:
-- 
