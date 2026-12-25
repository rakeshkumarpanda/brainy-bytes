-- 3.2 Choosing a data model
-- Program "jsonb.sql" from the lesson, from the Brainy Bytes System Design subject.
-- Run it on your own Postgres 16 in an empty database: psql -X -a -f jsonb.sql

CREATE TABLE product (
    id    bigint PRIMARY KEY,
    name  text    NOT NULL,
    price integer NOT NULL CHECK (price > 0),
    extra jsonb   NOT NULL DEFAULT '{}'            -- what differs from product to product
);
INSERT INTO product VALUES
    (1, 'T shirt', 500,  '{"size": "M", "colour": "blue"}'),
    (2, 'Lamp',    1200, '{"watt": 9, "socket": "E27"}'),
    (3, 'T shirt', 550,  '{"size": "L", "colour": "blue", "organic": true}'),
    (4, 'Cap',     300,  '{"color": "blue"}');

-- Everything blue. The arrow ->> takes one field out of the document as text.
SELECT id, name, extra ->> 'size' AS size FROM product WHERE extra ->> 'colour' = 'blue' ORDER BY id;

-- The same question with @>, which means: the left document contains the right one. A GIN index can answer it.
CREATE INDEX product_extra ON product USING gin (extra);
SELECT id FROM product WHERE extra @> '{"colour": "blue"}' ORDER BY id;

-- Who is missing, and why?
SELECT id, name, extra FROM product WHERE NOT extra ? 'colour' ORDER BY id;
