-- +goose Up
ALTER TABLE accounts ADD COLUMN email text NOT NULL;
CREATE UNIQUE INDEX accounts_email_idx ON accounts (email);

-- +goose Down
DROP INDEX accounts_email_idx;
ALTER TABLE accounts DROP COLUMN email;
