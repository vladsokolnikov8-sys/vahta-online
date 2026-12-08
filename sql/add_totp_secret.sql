-- Добавление секрета TOTP для Google Authenticator (2FA)
-- Выполнить один раз на существующей БД:
--   mysql -h127.0.0.1 -P8889 -uroot -proot vahta-online < sql/add_totp_secret.sql

ALTER TABLE users
  ADD COLUMN IF NOT EXISTS totp_secret VARCHAR(32) NULL COMMENT 'base32 secret for Google Authenticator' AFTER totp_enabled;

-- totp_enabled уже должен быть в схеме; если нет:
-- ALTER TABLE users ADD COLUMN totp_enabled TINYINT(1) NOT NULL DEFAULT 0 AFTER is_blocked;
