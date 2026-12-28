-- 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
-- Program "rights.sql" from the lesson, from the Brainy Bytes System Design subject.
-- Run it on your own Postgres 16 in an empty database: psql -X -a -f rights.sql

-- Roles for the coarse question, a condition for the fine one, both answered by the query that fetches the data.
CREATE TABLE member  (person text, role text, branch text, PRIMARY KEY (person, role, branch));
CREATE TABLE allowed (role text, action text, PRIMARY KEY (role, action));
CREATE TABLE invoice (id int PRIMARY KEY, branch text, author text, amount int, state text);

INSERT INTO allowed VALUES ('clerk', 'invoice.read'), ('clerk', 'invoice.write'), ('manager', 'invoice.read'), ('manager', 'invoice.approve');
INSERT INTO member  VALUES ('asha', 'manager', 'pune'), ('asha', 'clerk', 'pune'), ('ben', 'clerk', 'pune'), ('carl', 'manager', 'delhi');
INSERT INTO invoice VALUES (1, 'pune', 'ben', 400, 'open'), (2, 'pune', 'asha', 700, 'open'), (3, 'pune', 'ben', 90000, 'open'), (4, 'delhi', 'dev', 300, 'open');

-- what may asha do, collected from all her roles
SELECT m.branch, string_agg(DISTINCT a.action, ', ' ORDER BY a.action) AS actions
FROM member m JOIN allowed a USING (role) WHERE m.person = 'asha' GROUP BY m.branch;

-- approve: the role says yes, and the conditions add: your branch, not your own invoice, at most 50,000
PREPARE approve(text, int) AS
UPDATE invoice i SET state = 'approved by ' || $1
WHERE i.id = $2 AND i.state = 'open' AND i.author <> $1 AND i.amount <= 50000
  AND EXISTS (SELECT FROM member m JOIN allowed a USING (role)
              WHERE m.person = $1 AND m.branch = i.branch AND a.action = 'invoice.approve')
RETURNING id, state;

EXECUTE approve('asha', 1);
EXECUTE approve('asha', 2);
EXECUTE approve('asha', 3);
EXECUTE approve('asha', 4);
EXECUTE approve('ben', 3);
