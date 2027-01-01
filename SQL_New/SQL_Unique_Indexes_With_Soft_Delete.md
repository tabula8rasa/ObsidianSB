---
title: "Unique Indexes with Soft Delete"
aliases:
  - "Unique Email Addresses for Active Users"
tags:
  - databases
  - indexes
  - postgresql
  - mysql
  - soft-delete
---

# Unique Indexes with Soft Delete

**Soft deletion** keeps a row and marks it with a flag such as `is_deleted = true`. If an email address must be unique only among active users, a deleted account should release its address for reuse.

An ordinary unique index still checks every row, so a new account cannot reuse the address.

```sql
CREATE UNIQUE INDEX users_email_uq
ON users (email);
```

Choose one of the following alternatives in place of that index. Keeping the original index would still block reuse.

## PostgreSQL partial unique index

A [[Database_Indexes#Partial|partial index]] includes only rows that match its predicate.

```sql
CREATE UNIQUE INDEX users_active_email_uq
ON users (email)
WHERE is_deleted = false;
```

Two active users cannot share an email address. Once the first user is marked as deleted, a new user can register with that address.

If a timestamp records deletion, select active rows with `deleted_at IS NULL` instead.

```sql
CREATE UNIQUE INDEX users_active_email_uq
ON users (email)
WHERE deleted_at IS NULL;
```

## MySQL generated column

MySQL does not accept a `WHERE` clause in `CREATE INDEX`. Use a generated column that holds the address for active accounts and `NULL` for deleted accounts.

```sql
ALTER TABLE users
ADD COLUMN active_email VARCHAR(255)
GENERATED ALWAYS AS (
    CASE
        WHEN is_deleted = false THEN email
        ELSE NULL
    END
) STORED;
```

Index the generated value.

```sql
CREATE UNIQUE INDEX users_active_email_uq
ON users (active_email);
```

MySQL permits multiple `NULL` entries in a unique index, so deleted accounts can coexist.

## Why a composite key can fail

```sql
CREATE UNIQUE INDEX users_email_deleted_uq
ON users (email, is_deleted);
```

For a given non-null address and a two-valued flag, this index allows one active row and one deleted row. Delete an account, register again, then delete the second account. The second deletion would create a duplicate pair with `is_deleted = true`.

A distinct deletion timestamp can separate the historical rows.

```sql
CREATE UNIQUE INDEX users_email_deleted_at_uq
ON users (email, deleted_at);
```

Check how your database handles `NULL` in unique indexes. If two active rows can both have the same email and a null timestamp, this index fails to enforce the rule. Prefer a partial index or a generated column for active accounts.
