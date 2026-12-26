-- 3.1 Database basics for design
-- Program "first_table.sql" from the lesson, from the Brainy Bytes System Design subject.
-- Run it on your own Postgres 16 in an empty database: psql -X -a -f first_table.sql

-- A table is a name, a list of columns and a type for each column.
CREATE TABLE book (
    title     text,
    price     integer,          -- in rupees
    published date
);
INSERT INTO book (title, price, published) VALUES
    ('Dune',           450, '1965-08-01'),
    ('Emma',           250, '1815-12-23'),
    ('The Hobbit',     390, '1937-09-21'),
    ('Things Fall Apart', 320, '1958-06-17');

-- Which books cost less than 400 rupees, the cheapest first?
SELECT title, price FROM book WHERE price < 400 ORDER BY price;

-- How many books are there, and what is the average price?
SELECT count(*) AS books, round(avg(price), 1) AS average_price FROM book;

-- Change one row, then look at it.
UPDATE book SET price = 420 WHERE title = 'Dune';
SELECT * FROM book WHERE title = 'Dune';
