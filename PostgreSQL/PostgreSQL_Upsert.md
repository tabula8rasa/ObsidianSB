---
title: "Upserts in PostgreSQL"
aliases:
  - "INSERT ON CONFLICT"
tags:
  - sql
  - postgresql
---

# Upserts in PostgreSQL

An **upsert** inserts a row or updates an existing row when a unique key conflicts. PostgreSQL uses `INSERT ... ON CONFLICT` to choose what happens. Assume that `users.id` is a primary key.

## Skip a duplicate

```sql
INSERT INTO users (id, email)
VALUES (1, 'user@example.com')
ON CONFLICT (id) DO NOTHING;
```

If user 1 already exists, this statement leaves the row unchanged and raises no error for that conflict.

## Update the existing row

```sql
INSERT INTO users (id, email, name)
VALUES (1, 'user@example.com', 'Ivan')
ON CONFLICT (id)
DO UPDATE SET
    email = EXCLUDED.email,
    name = EXCLUDED.name;
```

`EXCLUDED.email` and `EXCLUDED.name` refer to the proposed row. Here the existing user receives the email address `user@example.com` and the name `Ivan`.

To skip the write when the name is already correct, compare the stored and proposed names with `IS DISTINCT FROM`. This comparison also handles `NULL`.

```sql
INSERT INTO users (id, name)
VALUES (1, 'Ivan')
ON CONFLICT (id)
DO UPDATE SET
    name = EXCLUDED.name
WHERE users.name IS DISTINCT FROM EXCLUDED.name;
```

## Choose the conflict target

A subscription is unique for a particular user and service. The following statement updates the status for the pair `(10, 5)`.

```sql
INSERT INTO subscriptions (user_id, service_id, status)
VALUES (10, 5, 'active')
ON CONFLICT (user_id, service_id)
DO UPDATE SET
    status = EXCLUDED.status;
```

The pair needs a matching unique index or a constraint such as this table definition fragment.

```sql
UNIQUE (user_id, service_id)
```

You can also name a constraint directly. This example skips a row if its email conflicts with `users_email_key`.

```sql
INSERT INTO users (id, email)
VALUES (1, 'user@example.com')
ON CONFLICT ON CONSTRAINT users_email_key
DO NOTHING;
```

## Return the affected row

```sql
INSERT INTO users (id, email)
VALUES (1, 'user@example.com')
ON CONFLICT (id)
DO UPDATE SET email = EXCLUDED.email
RETURNING *;
```

`RETURNING *` returns the row after insertion or update. A skipped row produces no result. To feed the returned row into an audit insert, use a [[PostgreSQL_Data_Modifying_CTEs|data-modifying common table expression]].
