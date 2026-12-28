-- 3.1 Database basics for design
-- Program "joins.sql" from the lesson, from the Brainy Bytes System Design subject.
-- Run it on your own Postgres 16 in an empty database: psql -X -a -f joins.sql

CREATE TABLE customer (id bigint PRIMARY KEY, name text NOT NULL);
CREATE TABLE book     (id bigint PRIMARY KEY, title text NOT NULL, price integer NOT NULL);
CREATE TABLE orders   (id bigint PRIMARY KEY, customer_id bigint NOT NULL REFERENCES customer);
CREATE TABLE order_item (
    order_id bigint  NOT NULL REFERENCES orders,
    book_id  bigint  NOT NULL REFERENCES book,
    copies   integer NOT NULL,
    PRIMARY KEY (order_id, book_id)
);
INSERT INTO customer VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Chen');
INSERT INTO book     VALUES (10, 'Dune', 450), (11, 'Emma', 250), (12, 'The Hobbit', 390);
INSERT INTO orders   VALUES (100, 1), (101, 1), (102, 2);
INSERT INTO order_item VALUES (100, 10, 1), (100, 11, 2), (101, 12, 1), (102, 10, 1);

-- 1. Who placed each order? One join.
SELECT o.id AS order_id, c.name
FROM orders o JOIN customer c ON c.id = o.customer_id ORDER BY o.id;

-- 2. What is inside each order? Three joins.
SELECT o.id AS order_id, c.name, b.title, i.copies, i.copies * b.price AS amount
FROM orders o
JOIN customer   c ON c.id = o.customer_id
JOIN order_item i ON i.order_id = o.id
JOIN book       b ON b.id = i.book_id
ORDER BY o.id, b.title;

-- 3. How many orders has each customer placed? A LEFT JOIN keeps customers without any.
SELECT c.name, count(o.id) AS orders
FROM customer c LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.name ORDER BY c.name;
