---
title: "LATERAL Joins in PostgreSQL"
aliases:
  - "Lateral Subqueries"
tags:
  - sql
  - postgresql
  - joins
---

# LATERAL Joins in PostgreSQL

**LATERAL** lets a subquery in `FROM` use values from a preceding table. To get each customer's latest order, filter by the current customer before sorting and applying `LIMIT 1`.

```sql
SELECT c.id, c.name, o.id AS last_order_id, o.created_at
FROM customers c
LEFT JOIN LATERAL (
    SELECT id, created_at
    FROM orders
    WHERE customer_id = c.id
    ORDER BY created_at DESC
    LIMIT 1
) o ON true;
```

The key expression is `WHERE customer_id = c.id`. Each customer supplies a different value for `c.id`.

## Which names can the subquery see?

This example deliberately fails. The ordinary derived table cannot reference `c.id` at the same level of `FROM`.

```sql
SELECT *
FROM customers c
LEFT JOIN (
    SELECT *
    FROM orders
    WHERE customer_id = c.id
) o ON true;
```

Add `LATERAL` to put the customer in scope.

```sql
SELECT *
FROM customers c
LEFT JOIN LATERAL (
    SELECT *
    FROM orders
    WHERE customer_id = c.id
) o ON true;
```

Think of the join as a loop. This describes the result independently of the physical execution plan.

```text
For each customer
    Supply the current customer's values to the subquery
    Fetch that customer's orders
    Join the resulting rows to the customer
```

## Decide whether to keep customers without orders

Use `CROSS JOIN LATERAL` when a customer needs at least one order to appear.

```sql
SELECT c.name, o.id
FROM customers c
CROSS JOIN LATERAL (
    SELECT id
    FROM orders
    WHERE customer_id = c.id
    ORDER BY created_at DESC
    LIMIT 1
) o;
```

Use `LEFT JOIN LATERAL` to keep all customers. If the subquery returns no rows, the order columns are `NULL`. The filter inside the subquery already matches the customer, so `ON true` accepts every returned row.

```sql
SELECT c.name, o.id
FROM customers c
LEFT JOIN LATERAL (
    SELECT id
    FROM orders
    WHERE customer_id = c.id
    ORDER BY created_at DESC
    LIMIT 1
) o ON true;
```

## Find each customer's latest order

The `customers` table contains three people.

| id | name |
| ---: | --- |
| 1 | Иван |
| 2 | Анна |
| 3 | Олег |

The `orders` table contains two orders for Ivan, one for Anna and none for Oleg.

| id | customer_id | created_at | amount |
| ---: | ---: | --- | ---: |
| 10 | 1 | 2026-03-01 | 1000 |
| 11 | 1 | 2026-03-05 | 1500 |
| 12 | 2 | 2026-03-03 | 700 |

```sql
SELECT
    c.id,
    c.name,
    o.id AS last_order_id,
    o.created_at,
    o.amount
FROM customers c
LEFT JOIN LATERAL (
    SELECT id, created_at, amount
    FROM orders
    WHERE customer_id = c.id
    ORDER BY created_at DESC
    LIMIT 1
) o ON true
ORDER BY c.id;
```

| id | name | last_order_id | created_at | amount |
| ---: | --- | ---: | --- | ---: |
| 1 | Иван | 11 | 2026-03-05 | 1500 |
| 2 | Анна | 12 | 2026-03-03 | 700 |
| 3 | Олег | NULL | NULL | NULL |

Order 11 wins because March 5 is later than March 1. If dates can tie, add a tie-breaker such as `id DESC` to the inner sort for a predictable choice.

## Find the two largest orders per customer

```sql
SELECT
    c.name,
    o.id AS order_id,
    o.created_at,
    o.amount
FROM customers c
LEFT JOIN LATERAL (
    SELECT id, created_at, amount
    FROM orders
    WHERE customer_id = c.id
    ORDER BY amount DESC
    LIMIT 2
) o ON true
ORDER BY c.name, o.amount DESC;
```

The inner sort and limit now select up to two orders by amount for each customer. Change the limit to three for the top three. The outer sort controls presentation.

## Pass a row value to a function

```sql
SELECT t.n, g.val
FROM (VALUES (2), (4), (1)) AS t(n)
CROSS JOIN LATERAL generate_series(1, t.n) AS g(val);
```

| n | val |
| ---: | ---: |
| 2 | 1 |
| 2 | 2 |
| 4 | 1 |
| 4 | 2 |
| 4 | 3 |
| 4 | 4 |
| 1 | 1 |

Each call to `generate_series` takes its upper bound from `t.n`. The same pattern can expand a JSON value or array per row. PostgreSQL permits table functions to reference preceding items even when the keyword is omitted.

## Compare with a window function

```sql
SELECT *
FROM (
    SELECT
        c.name,
        o.id,
        o.created_at,
        row_number() OVER (
            PARTITION BY c.id
            ORDER BY o.created_at DESC
        ) AS rn
    FROM customers c
    LEFT JOIN orders o ON o.customer_id = c.id
) t
WHERE rn = 1;
```

Here `row_number()` ranks orders within each customer partition. Filtering on `rn = 1` keeps the first row. A lateral subquery is often easier to read when each customer needs a custom filter, sort or limit. A window function makes the rank available to the outer query.

## Try all three joins in a scratch database

> [!warning] This script drops the existing `orders` and `customers` tables. Run it only in a disposable PostgreSQL database.

This larger example creates four customers and six orders. The generated order IDs start at 1.

```sql
-- Remove previous test tables
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;

-- Create tables
CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(id),
    created_at DATE NOT NULL,
    amount NUMERIC(10,2) NOT NULL
);

-- Insert sample rows
INSERT INTO customers (name) VALUES
('Иван'),
('Анна'),
('Олег'),
('Мария');

INSERT INTO orders (customer_id, created_at, amount) VALUES
(1, DATE '2026-03-01', 1000.00),
(1, DATE '2026-03-05', 1500.00),
(1, DATE '2026-03-10', 900.00),
(2, DATE '2026-03-03', 700.00),
(2, DATE '2026-03-08', 1200.00),
(4, DATE '2026-03-02', 500.00);

-- Check the sample data
SELECT * FROM customers ORDER BY id;
SELECT * FROM orders ORDER BY customer_id, created_at;

-- 1. Latest order per customer
SELECT
    c.id AS customer_id,
    c.name,
    o.id AS last_order_id,
    o.created_at,
    o.amount
FROM customers c
LEFT JOIN LATERAL (
    SELECT id, created_at, amount
    FROM orders
    WHERE customer_id = c.id
    ORDER BY created_at DESC
    LIMIT 1
) o ON true
ORDER BY c.id;

-- 2. Two largest orders per customer
SELECT
    c.id AS customer_id,
    c.name,
    o.id AS order_id,
    o.created_at,
    o.amount
FROM customers c
LEFT JOIN LATERAL (
    SELECT id, created_at, amount
    FROM orders
    WHERE customer_id = c.id
    ORDER BY amount DESC
    LIMIT 2
) o ON true
ORDER BY c.id, o.amount DESC;

-- 3. Customers with at least one order
--    CROSS JOIN LATERAL drops customers without orders
SELECT
    c.id AS customer_id,
    c.name,
    o.id AS last_order_id,
    o.created_at,
    o.amount
FROM customers c
CROSS JOIN LATERAL (
    SELECT id, created_at, amount
    FROM orders
    WHERE customer_id = c.id
    ORDER BY created_at DESC
    LIMIT 1
) o
ORDER BY c.id;
```

Check the last three result sets in order.

1. All four customers appear. Oleg has null order fields.
2. Each customer has at most two orders. Ivan's amounts are 1500 and 1000, even though his latest order was for 900.
3. Only Ivan, Anna and Maria remain. Oleg has no matching order.
