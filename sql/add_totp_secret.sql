-- Добавление колонок TOTP для Google Authenticator (2FA)
-- Совместимо с MySQL 8.0 (идемпотентно, можно запускать многократно)
-- Применение:
--   mysql -h127.0.0.1 -P8889 -uroot -proot vahta-online < sql/add_totp_secret.sql

SET @db := DATABASE();

SET @sql := IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'users' AND COLUMN_NAME = 'totp_enabled') = 0,
    'ALTER TABLE users ADD COLUMN totp_enabled TINYINT(1) NOT NULL DEFAULT 0',
    'SELECT ''totp_enabled: already exists'''
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql := IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'users' AND COLUMN_NAME = 'totp_secret') = 0,
    'ALTER TABLE users ADD COLUMN totp_secret VARCHAR(64) NULL COMMENT ''base32 secret for Google Authenticator'' AFTER totp_enabled',
    'SELECT ''totp_secret: already exists'''
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;
