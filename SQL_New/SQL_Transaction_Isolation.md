---
title: "SQL Transaction Isolation"
aliases:
  - "Transaction Isolation Levels"
  - "SQL Isolation Levels and Concurrency Anomalies"
tags:
  - sql
  - databases
  - transactions
  - isolation
---

# SQL Transaction Isolation

A **transaction isolation level** determines which effects of concurrent transactions a transaction can observe. The database enforces those guarantees by choosing which row versions to show, when to make operations wait and when to abort a transaction.

Suppose you read a product's stock of `qty = 10`. A second transaction sets it to `7` and commits before you read again.

- At `READ COMMITTED`, your second query can return `7`.
- With a transaction-wide snapshot, your second ordinary read still returns `10`.
- At `SERIALIZABLE`, the database must also ensure that the transactions' combined actions make sense in some serial order. It can make one wait or abort one if necessary.

## What can go wrong?

### Dirty read

Transaction A changes a value. B reads the new value before A commits. A rolls back, leaving B with a value that never became part of the committed data.

![[Pasted image 20260407202621.png]]

### Non-repeatable read

Transaction B reads **the same row twice**. Another transaction commits an update between the reads, so B gets different values.

![[Pasted image 20260407202704.png]]

For example, if B runs this query before and after another transaction changes the balance from `100` to `70`, it can see both values at `READ COMMITTED`.

```sql
SELECT balance FROM account WHERE id = 1;
```

### Phantom read

Transaction B repeats a query and finds a different **set of matching rows**. Another transaction might have inserted or deleted a qualifying row, or changed a value so a row enters or leaves the set.

![[Pasted image 20260407202721.png]]

```sql
SELECT * FROM orders WHERE amount > 1000;
```

The difference can show up even if the query returns only a count.

```sql
SELECT COUNT(*) FROM orders WHERE status = 'NEW';
```

The first count is `10`. Another transaction inserts a new order with status `NEW` and commits. The second count is `11`. Here the membership of the group changed. In the balance example, the value of a particular row changed.

### Lost update

Two transactions read the same value, calculate new values independently and write them back. The later write overwrites the earlier result. For example, two buyers each read a stock of `10` and each writes back `9`. After both sales the stock should be `8`.

![[Pasted image 20260407202646.png]]

### Write skew

Two transactions each read a consistent snapshot and decide that a change is safe. They update **different rows**, yet the combined changes violate a rule that spans those rows. The [[#Why snapshot isolation can allow write skew|on-call doctors example]] shows why checking for simultaneous writes to the same row misses this case.

## How locks and row versions affect concurrency

With **lock-based isolation**, a reader can take a shared lock and a writer can take an exclusive lock. An incompatible request waits for the lock holder to release the resource. See [[Database_Lock_Types|database lock types]] for examples.

With **multiversion concurrency control (MVCC)**, the database keeps versions of rows. An ordinary read can use a version visible to its snapshot while another transaction writes a newer version. This reduces waits between readers and writers. Writers can still conflict with one another.

Database engines combine these mechanisms. PostgreSQL relies heavily on MVCC. SQL Server can use locking reads or row versioning, depending on configuration. MySQL's InnoDB engine can use gap locks and next-key locks to protect spaces between index entries. **The same isolation level name can give different behavior across engines.**

![[Pasted image 20260407202815.png]]

![[Pasted image 20260407202909.png]]

## Compare the guarantees

The table describes the minimum guarantees of the four standard SQL levels and includes snapshot isolation as a separate model for comparison. An engine can provide stronger guarantees.

| Level or model | What an ordinary read can see | What can still go wrong |
| --- | --- | --- |
| `READ UNCOMMITTED` | Even another transaction's intermediate changes | Dirty reads, non-repeatable reads, phantoms and lost updates |
| `READ COMMITTED` | Only committed changes from other transactions, potentially different on each statement | Non-repeatable reads, phantoms and some lost updates |
| `REPEATABLE READ` | Stable values for previously read rows | Phantoms in some engines, write skew and other serialization anomalies |
| Snapshot isolation | A fixed view of committed data across the transaction | Write skew across different rows |
| `SERIALIZABLE` | Results consistent with some serial order | No serialization anomalies among committed transactions at this level |

In all examples, the reader can also see its own prior changes. The comparisons concern changes by **other** transactions.

### READ UNCOMMITTED

This level offers the fewest read guarantees. An engine that supports dirty reads can avoid some read waits at the cost of exposing uncommitted data. Conflicting writes to the same row still typically block each other.

Some MVCC systems never expose dirty data. In PostgreSQL, requesting `READ UNCOMMITTED` gives `READ COMMITTED` behavior.

### READ COMMITTED

This is a common choice for online transaction processing (OLTP) when the application tolerates changes between statements. In PostgreSQL, each ordinary `SELECT` gets a snapshot as of the start of that statement. A later query in the same transaction can see intervening commits.

In a locking implementation, a reader can wait for a writer to commit or roll back. Read locks tend to be short-lived, while a writer typically holds its exclusive lock until the transaction ends. With MVCC, an ordinary reader can see an older committed version immediately.

Two writers targeting the same row still conflict. Even if one waits, it may overwrite a value calculated earlier by the other writer. The risk of a lost update depends on the engine and the read–modify–write pattern.

### REPEATABLE READ

Repeat the following query inside a transaction, assuming you do not change the row yourself.

```sql
SELECT status FROM users WHERE id = 10;
```

Both reads return the same status. A locking implementation can hold a shared lock until the transaction ends, preventing a concurrent update to that row. An MVCC implementation can let another writer commit and keep showing the reader the earlier version.

The SQL standard still permits phantoms here. Locking the rows already read can leave gaps open for new matching rows. PostgreSQL uses a stable snapshot for `REPEATABLE READ`, so ordinary reads also avoid phantoms. Write skew remains possible.

### Why snapshot isolation can allow write skew

**Snapshot isolation (SI)** gives a transaction one consistent view of committed data from the point when its snapshot is established. The exact timing varies by engine. Later commits remain invisible to ordinary reads in that transaction.

If two concurrent transactions try to change the same row, one typically has to abort and retry. The conflict may surface during the update or at commit. One implementation strategy is called *first updater wins*.

Consider the rule that **at least one doctor must remain on call**.

| Step | Transaction 1 | Transaction 2 |
| --- | --- | --- |
| 1 | Sees doctors A and B on call | Sees doctors A and B on call |
| 2 | Takes A off duty, counting on B | Takes B off duty, counting on A |
| 3 | Commits the change to A's row | Commits the change to B's row |

The writers never touch the same row, so both can commit under SI. Nobody remains on call. In either serial order, the second transaction would see only one doctor on duty and decline the change. A consistent view alone cannot guarantee that the combined result has a valid serial order.

SQL Server exposes `SNAPSHOT` isolation. PostgreSQL's `REPEATABLE READ` provides snapshot isolation. Oracle also uses row versioning, with different terminology and guarantees.

### SERIALIZABLE

**Serializability** means that concurrent transactions which commit have the same observable effect as some one-at-a-time execution. The engine can still run them in parallel. This rules out dirty reads, non-repeatable reads, phantoms, lost updates and write skew when the relevant reads and writes are part of those transactions.

A locking engine can protect ranges or predicates as well as specific rows. For example, a range lock can prevent another transaction from inserting a product priced at `150` into this result set.

```sql
SELECT * FROM products WHERE price BETWEEN 100 AND 200;
```

PostgreSQL uses **Serializable Snapshot Isolation (SSI)**. Transactions work with snapshots while the database tracks dependencies between reads and writes. If it detects a pattern that could lead to a serialization anomaly, it can abort a transaction. The application must be prepared to [[SQL_Transaction_Error_Handling|retry the entire transaction]].

## Choose a level by the rule you need to protect

| Level or model | Typical waits and conflicts | When to consider it |
| --- | --- | --- |
| `READ UNCOMMITTED` | Few read restrictions, competing writes can still wait | Only if reading values that may disappear is acceptable |
| `READ COMMITTED` | A reader waits for a writer or reads an older version. Same-row writers contend. | Short operations that tolerate newer committed values between queries |
| `REPEATABLE READ` | Read locks may last until commit, or the engine retains a snapshot | Repeated reads of the same rows must agree. Check how the engine handles phantoms. |
| Snapshot isolation | Ordinary readers and writers rarely block each other. Same-row writes can fail. | A report or calculation needs a stable view across queries |
| `SERIALIZABLE` | Range locks, dependency checks, waits or retries can reduce throughput | Decisions depend on rules spanning multiple rows or queries, such as maintaining an on-call doctor |

Choose the guarantees first, then check how your database supplies them. The cost of stronger isolation may appear as longer waits, more retries or both.
