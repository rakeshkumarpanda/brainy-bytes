-- name: CreateAccount :one
INSERT INTO accounts (owner, balance)
VALUES ($1, $2)
RETURNING *;

-- name: GetAccount :one
SELECT * FROM accounts
WHERE id = $1;

-- name: ListAccounts :many
SELECT * FROM accounts
ORDER BY id;

-- name: AddBalance :one
UPDATE accounts
SET balance = balance + sqlc.arg(amount)
WHERE id = sqlc.arg(id)
RETURNING *;

-- name: ClaimTransfer :one
INSERT INTO transfers (from_id, to_id, amount, idem_key)
VALUES (sqlc.arg(from_id), sqlc.arg(to_id), sqlc.arg(amount), sqlc.arg(idem_key)::text)
ON CONFLICT (idem_key) DO NOTHING
RETURNING *;

-- name: GetTransferByKey :one
SELECT * FROM transfers
WHERE idem_key = sqlc.arg(idem_key)::text;

-- name: GetReceipt :one
SELECT t.id, t.amount, f.owner AS from_owner, r.owner AS to_owner
FROM transfers t
JOIN accounts f ON f.id = t.from_id
JOIN accounts r ON r.id = t.to_id
WHERE t.id = $1;
