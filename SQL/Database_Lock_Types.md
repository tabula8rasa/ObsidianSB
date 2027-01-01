---
title: "Database Lock Types"
aliases:
  - "9 Types of Data Locks"
  - "Database Lock Modes and Granularity"
tags:
  - sql
  - sql-server
  - locking
---

# Database Lock Types

A lock's **mode** determines which concurrent operations are compatible. Its **granularity** determines how much data it covers. For example, an exclusive lock on account `10` can stop another writer from changing that account while leaving neighboring accounts available.

The examples use Microsoft SQL Server terminology, especially for update, bulk update, and key-range locks. Actual lock choices depend on the database engine, isolation level, and access path.

## Lock modes and protected resources

### 1. Shared lock (`S`)

A locking read can acquire a shared lock on the resource it reads.

```sql
SELECT balance
FROM accounts
WHERE id = 10;
```

Other readers can acquire shared locks on the same resource. A writer needs an exclusive lock and must wait until conflicting shared locks are released.

```text
Transaction 1 reads the row and holds S.
Transaction 2 reads the same row with S.
Transaction 3 tries to change the row and waits for X.
```

### 2. Exclusive lock (`X`)

`INSERT`, `UPDATE`, and `DELETE` can take exclusive locks to protect changes. Only one transaction can hold an exclusive lock on a given resource at a time.

```sql
UPDATE accounts
SET balance = balance - 100
WHERE id = 10;
```

Another transaction cannot change that row while the exclusive lock is held. In a traditional locking model, readers requesting a shared lock must also wait. With multiversion concurrency control (MVCC), a snapshot read may still see the previous version. Traditional write locks typically last until `COMMIT` or `ROLLBACK`.

### 3. Update lock (`U`)

An update lock reserves a resource for a possible change. Consider two transactions that retain their shared locks after reading the same row.

```text
Transaction 1 holds S and requests X.
Transaction 2 holds S and requests X.
Each waits for the other to release S.
```

This is a conversion deadlock. SQL Server allows only one update lock on the resource, so a second would-be updater waits before it can acquire its own update lock. Shared readers can still proceed. The first updater converts its lock to exclusive before writing.

Run both statements in the same transaction to keep the reservation between them.

```sql
SELECT *
FROM accounts WITH (UPDLOCK)
WHERE id = 10;
```

The balance is still unchanged. The next statement performs the debit.

```sql
UPDATE accounts
SET balance = balance - 100
WHERE id = 10;
```

### 4. Schema locks (`Sch-S` and `Sch-M`)

Schema locks keep an object's structure stable while queries use it. Suppose one session is running this query.

```sql
SELECT *
FROM users;
```

A second session tries to remove a column the query may still need.

> [!warning] Dropping the column removes its values. Use a disposable table for this demonstration.

```sql
ALTER TABLE users
DROP COLUMN email;
```

Several queries can hold **schema stability** locks (`Sch-S`) simultaneously. The second session needs a **schema modification** lock (`Sch-M`) and waits for those queries to finish. This restrictive mode conflicts with other locks on the object. Operations such as `ALTER TABLE`, `DROP TABLE`, `CREATE INDEX`, and `TRUNCATE TABLE` may require it for some or all of their execution.

### 5. Bulk update lock (`BU`)

SQL Server can use a bulk update lock when loading many rows at once. This reduces the overhead of tracking individual row locks. Under suitable conditions, concurrent bulk loaders can share the table while conflicting ordinary operations wait.

```sql
BULK INSERT sales
FROM 'sales.csv';
```

The command alone does not guarantee a `BU` lock. Bulk loading often uses table locking. Another way to request a table lock during a large insert is the `TABLOCK` hint.

```sql
INSERT INTO target_table WITH (TABLOCK)
SELECT *
FROM source_table;
```

This second example requests table granularity. Its lock mode can differ from that of `BULK INSERT`. The database engine, recovery model, indexes, and command options affect how the load runs and how much work it logs.

### 6. Key-range lock

A key-range lock protects indexed keys and the gaps between them. This can prevent a **phantom read**, where a repeated query finds a new matching row within the same transaction.

```sql
SELECT *
FROM orders
WHERE amount BETWEEN 1000 AND 2000;
```

Suppose the matching amounts are initially as follows.

```text
1200
1500
1800
```

If a second transaction inserts and commits an order for `1600`, the first transaction could see that additional row on its next read. Under locking `SERIALIZABLE` isolation, SQL Server can protect the range covering `1000` through `2000`. The insert then waits until the first transaction ends. A suitable index lets the engine protect this range efficiently.

## Lock granularity

### 7. Row-level lock

A row-level lock covers an individual row. A statement may acquire several such locks.

```sql
UPDATE users
SET status = 'blocked'
WHERE id = 15;
```

With a suitable access path, the effect on competing writers can be as narrow as this.

```text
Row 14   available
Row 15   locked
Row 16   available
```

This supports many concurrent requests against different rows. Each lock consumes memory, though. Tracking thousands or millions of locks can become expensive. An engine may choose page locks or escalate many fine-grained locks to a table lock.

### 8. Page-level lock

A page is a fixed-size block that can hold several rows. A standard SQL Server data page occupies 8 KB.

```text
Page 1
  Row 1
  Row 2
  Row 3
  Row 4
```

If updating row 2 takes an exclusive page lock, operations on rows 1, 3, and 4 may also wait. Page locks reduce the lock count and memory cost when changing neighboring rows, at the expense of concurrency.

### 9. Table-level lock

A table lock covers the entire table. When a statement changes most rows, managing a single lock can cost less than tracking hundreds of thousands of individual locks.

```sql
UPDATE products
SET price = price * 1.1;
```

This simplifies lock management for bulk work. The cost is that even unrelated writes can stall. For example, consider a table-wide exclusive lock on `users`.

```text
Transaction 1 holds X on users.
Transaction 2 wants to update id = 100 and waits.
Transaction 3 wants to update id = 500 and also waits.
```

## How to read a lock description

```sql
UPDATE users
SET balance = 500
WHERE id = 10;
```

This statement might take an **exclusive** lock at **row** granularity. A read might take a shared page lock, and a bulk change might take an exclusive table lock.

| Lock | What it tells you |
| --- | --- |
| Shared (`S`) | A reader needs the data to remain stable. |
| Exclusive (`X`) | A writer is protecting a change. |
| Update (`U`) | A reader plans to modify the data. |
| Schema | A query needs a stable object definition or an operation needs to change it. |
| Bulk update | A load needs coordinated access to a table. |
| Key-range | An indexed interval needs protection against inserts. |
| Row | The lock covers one row. |
| Page | The lock covers rows stored together on one page. |
| Table | The lock covers every row in the table. |

When diagnosing a wait, check both the requested mode and the resource it covers. Two updates to different rows can still conflict on a shared page or table.
