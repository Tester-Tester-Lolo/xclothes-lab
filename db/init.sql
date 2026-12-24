-- x-clothes demo data. Safe to run again: it recreates the tables.
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
CREATE TABLE products (
  id        INT PRIMARY KEY,
  name      TEXT NOT NULL,
  price_egp INT  NOT NULL,
  stock     INT  NOT NULL
);
CREATE TABLE orders (
  id         TEXT PRIMARY KEY,
  items      JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
INSERT INTO products VALUES
  (417, 'Grey wool pullover',   1450,  3),
  (418, 'Snow-white scarf',      390, 25),
  (419, 'Concrete-grey beanie',  260, 12);
