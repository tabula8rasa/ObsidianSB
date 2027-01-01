---
title: "Data-Modifying CTEs in PostgreSQL"
aliases:
  - "Writeable CTE"
tags:
  - sql
  - postgresql
  - cte
---

# Data-Modifying CTEs in PostgreSQL

A **data-modifying common table expression (CTE)** performs a write inside `WITH`. Its `RETURNING` clause exposes the affected rows to the rest of the statement. For example, you can create a user and log the generated ID in one statement.

## Pass an inserted ID to another table

```sql
WITH ins AS (
    INSERT INTO users(name, email)
    VALUES ('Анна', 'anna@example.com')
    RETURNING id, email
)
INSERT INTO user_log(user_id, action, details)
SELECT id, 'create', email
FROM ins;
```

The insert creates Anna's account. The outer insert reads the new ID and email from `ins` and records the action in `user_log`. No second lookup is needed. The same technique works for parent and child inserts.

If the caller needs the generated values directly, read them with `SELECT`.

```sql
WITH new_user AS (
    INSERT INTO users(name, email)
    VALUES ('Иван', 'ivan@example.com')
    RETURNING id, name, email
)
SELECT *
FROM new_user;
```

The result includes Ivan's generated `id`, even when a `serial` or identity column supplies it by default.

## What the CTE name represents

An ordinary CTE exposes the rows from a query.

```sql
WITH x AS (
    SELECT ...
)
SELECT * FROM x;
```

A writable CTE exposes exactly the columns in `RETURNING`.

```sql
WITH x AS (
    UPDATE ...
    RETURNING ...
)
SELECT * FROM x;
```

PostgreSQL supports `INSERT`, `UPDATE` and `DELETE` here. PostgreSQL 17 and later also support `MERGE` in a CTE. The resulting rows can feed a `SELECT`, `INSERT`, `UPDATE` or `DELETE` within the same statement.

## Update prices or record an audit entry

```sql
WITH upd AS (
    UPDATE products
    SET price = price * 1.10
    WHERE category = 'books'
    RETURNING id, name, price
)
SELECT *
FROM upd;
```

Only updated books appear. By default `UPDATE ... RETURNING` supplies the new values, so a price of 100 becomes 110.

```sql
WITH upd AS (
    UPDATE accounts
    SET balance = balance - 100
    WHERE id = 1
    RETURNING id, balance
)
INSERT INTO audit(account_id, action, new_balance)
SELECT id, 'debit', balance
FROM upd;
```

The audit row records the balance after the debit. If account 1 does not exist, the update returns no rows and the audit insert has no input.

## Move deleted rows into an archive

> [!warning] This statement removes January 2025 rows from `products`. Check the date filter and column compatibility with `products_log` before running it.

```sql
WITH moved_rows AS (
    DELETE FROM products
    WHERE date >= DATE '2025-01-01'
      AND date <  DATE '2025-02-01'
    RETURNING *
)
INSERT INTO products_log
SELECT * FROM moved_rows;
```

The interval includes January 1 and excludes February 1. `DELETE ... RETURNING` supplies the former values to the archive insert. Both writes belong to the same statement.

## What happens without RETURNING

> [!warning] The next example deletes every row from both tables. Use disposable tables only.

```sql
WITH t AS (
    DELETE FROM foo
)
DELETE FROM bar;
```

Both deletes execute even though the outer statement never reads `t`. Without `RETURNING`, there is no result relation to query by that name.

## Why rereading the table gives the old value

The modifying CTEs and the main statement share a snapshot. Their execution order is unspecified. A scan of the base table sees the original data. To pass changes between parts of the statement, read the CTE result.

Suppose item 10 starts with `qty = 5`. Run the following alternatives separately from that same initial state.

```sql
WITH a AS (
    UPDATE items
    SET qty = qty - 1
    WHERE id = 10
    RETURNING *
)
SELECT *
FROM items
WHERE id = 10;
```

The outer query reads `items`, so it sees 5 even though the update reduces the stored quantity to 4.

```sql
WITH a AS (
    UPDATE items
    SET qty = qty - 1
    WHERE id = 10
    RETURNING id, qty
)
SELECT *
FROM a;
```

Here the outer query reads `a`, so it sees 4. The difference is the source named in `FROM`.

## Execution rules

- Attach the modifying `WITH` clause to the top-level statement.
- Each modifying CTE executes **once and to completion**, even if the outer query ignores its output. A read-only CTE may stop when the caller has enough rows.
- Avoid targeting the same row twice in one statement. You cannot reliably choose which modification takes effect.
- A data-modifying CTE cannot refer recursively to itself.

## Reusable patterns

Replace the ellipses with expressions, values and filters for your schema.

### Insert and read the generated key

```sql
WITH x AS (
    INSERT INTO t(col1, col2)
    VALUES (...)
    RETURNING id, col1
)
SELECT * FROM x;
```

### Update and return the new values

```sql
WITH x AS (
    UPDATE t
    SET col = ...
    WHERE ...
    RETURNING id, col
)
SELECT * FROM x;
```

### Delete and archive the previous values

```sql
WITH x AS (
    DELETE FROM t
    WHERE ...
    RETURNING *
)
INSERT INTO t_archive
SELECT * FROM x;
```

## Sources

- [PostgreSQL data-modifying statements in WITH](https://www.postgresql.org/docs/current/queries-with.html)
- [Returning data from modified rows](https://www.postgresql.org/docs/current/dml-returning.html)
- [PostgreSQL UPDATE](https://www.postgresql.org/docs/current/sql-update.html)
