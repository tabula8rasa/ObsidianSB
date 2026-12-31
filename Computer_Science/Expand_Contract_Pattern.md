---
title: "Expand–Contract Pattern"
aliases:
  - "Zero Downtime Schema Migration"
  - "Parallel Change"
tags:
  - databases
  - postgresql
  - deployment
---

# Expand–Contract Pattern

**Expand–Contract** keeps old and new application versions compatible during a rolling deployment. Add the new schema alongside the old one, migrate the data and application, then remove the old schema.

## 1. Start with the current service

Suppose a PostgreSQL service reads and writes `users.email`, a nullable text column. Renaming it directly to `email_address` would break queries from instances still using `email`.

## 2. Expand

Add the new column while the current service continues using `email`.

```sql
ALTER TABLE users ADD COLUMN email_address TEXT;
```

## 3. Write to both columns

Deploy a version that still reads `email` but sets both columns in the same statement on every insert and update.

```sql
UPDATE users
SET email = $1, email_address = $1
WHERE id = $2;
```

## 4. Backfill existing rows

**Wait until every writer uses both columns**, including background jobs. During rollout, an old writer could have changed `email` after a newer instance populated `email_address`.

Copy mismatched values in batches. Commit each batch separately and repeat until the statement updates zero rows.

```sql
UPDATE users
SET email_address = email
WHERE id IN (
    SELECT id FROM users
    WHERE email_address IS DISTINCT FROM email
    ORDER BY id
    LIMIT 1000
);
```

`IS DISTINCT FROM` catches stale values and skips rows where both columns are `NULL`.

## 5. Switch reads

Read from `email_address`. Keep writing both columns so instances that still read `email` see current data.

## 6. Stop writing the old column

Once every all readers uses `email_address`, deploy a version that writes only to that column. From this point on, rolling back to a version that reads `email` risks serving stale data.

## 7. Contract

**Dropping the column deletes its data.** Confirm that no running service, job, or planned rollback depends on `email`.

```sql
ALTER TABLE users DROP COLUMN email;
```

## Rollout at a glance

| Application version | Reads | Writes |
| --- | --- | --- |
| Original | `email` | `email` |
| Dual write | `email` | Both columns |
| After backfill | `email_address` | Both columns |
| Final | `email_address` | `email_address` |

Expand–Contract handles application compatibility. PostgreSQL still needs table locks for both `ALTER TABLE` statements. Use a short `lock_timeout` and retry later if the lock is busy.
