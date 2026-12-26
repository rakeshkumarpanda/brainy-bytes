-- +goose Up
ALTER TABLE transfers ADD COLUMN idem_key text UNIQUE;

-- +goose Down
ALTER TABLE transfers DROP COLUMN idem_key;
