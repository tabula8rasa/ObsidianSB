---
title: "Oracle Quiz on Interview Scenarios"
aliases:
  - "Oracle Interview Scenarios Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Interview Scenarios

Explain your first step aloud before choosing an answer. Assume Oracle 19c and state any recovery or concurrency constraints that affect your choice.

[[00_Oracle_Index|Oracle interview guide]]

## 89. Loading 100 million rows

Which approach would you evaluate first for a fast bulk load into a partitioned table?

- A. Stage with `INSERT /*+ APPEND PARALLEL */`, evaluate `NOLOGGING` and index maintenance, then use `EXCHANGE PARTITION`
- B. Insert in a PL/SQL loop and commit every row
- C. Run a single unhinted `INSERT` with all indexes enabled
- D. Delete the old data and insert it again

> [!success]- Answer
> **A.** Load and validate a staging table before exchanging it into place. Check eligibility for parallel data manipulation language (DML) operations, index requirements and recovery needs before reducing logging or disabling indexes.

[[Oracle_Review_Scenarios#89. How would you load 100 million rows quickly?|Review topic 89]]

## 90. A sudden slowdown

A query that ran quickly yesterday is slow today. Where do you start?

- A. Immediately raise the degree of parallelism
- B. Recreate the table
- C. Add hints
- D. Check statistics freshness, compare E-Rows with A-Rows in `ALLSTATS LAST` and look for a plan change

> [!success]- Answer
> **D.** Compare estimated and actual rows after collecting runtime statistics. Check whether bind peeking or a plan baseline affected the chosen plan.

[[Oracle_Review_Scenarios#90. Why did a query suddenly slow down?|Review topic 90]]

## 91. Removing every row

How does `TRUNCATE` differ from `DELETE` on an ordinary permanent heap table?

- A. `TRUNCATE` is a reversible data manipulation statement
- B. `TRUNCATE` is a data definition statement that commits implicitly, resets the HWM and avoids per-row delete undo
- C. `TRUNCATE` leaves the HWM in place
- D. `TRUNCATE` fires row-level delete triggers

> [!success]- Answer
> **B.** `DELETE` generates row undo, can be rolled back before commit and leaves the high water mark (HWM) in place. `TRUNCATE` can still generate undo for metadata changes.

[[Oracle_Review_Scenarios#91. How do TRUNCATE and DELETE differ?|Review topic 91]]

## 92. Consistent reads

How does Oracle multiversion concurrency control (MVCC) differ from PostgreSQL’s?

- A. Oracle keeps old heap versions and requires `VACUUM`
- B. Both implementations are identical
- C. Oracle uses undo, avoids PostgreSQL-style `VACUUM` and can raise `ORA-01555`
- D. Oracle has no MVCC

> [!success]- Answer
> **C.** Oracle reconstructs older data using undo. If required history is unavailable, a long-running query can fail with “snapshot too old.”

[[Oracle_Review_Scenarios#92. How does Oracle MVCC differ from PostgreSQL?|Review topic 92]]

## 93. Upsert failures

Which Oracle upsert statement would you choose, and what can `ORA-30926` mean?

- A. `MERGE` with an ambiguous source set
- B. `MERGE` with a missing table
- C. `INSERT ... ON CONFLICT` with a duplicate
- D. `UPDATE ... FROM` with a deadlock

> [!success]- Answer
> **A.** Ensure each target row has a single matching source row. If duplicates exist, apply a deterministic business rule before merging.

[[Oracle_Review_Scenarios#93. How do you implement an upsert?|Review topic 93]]

## 94. Changing results

Two successive `SELECT` statements return different data in one `READ COMMITTED` transaction. Why?

- A. A database bug
- B. An `ORA-01555` error
- C. The transaction is serializable
- D. Each statement gets its own snapshot, so the second can see another session’s intervening commit

> [!success]- Answer
> **D.** For a common snapshot, start a `READ ONLY` transaction with `SET TRANSACTION READ ONLY` or use `SERIALIZABLE`.

[[Oracle_Review_Scenarios#94. Why did two SELECT statements return different results?|Review topic 94]]

## 95. Joining large tables

A join between two partitioned tables of 500 million rows each is slow. What should you inspect first?

- A. Only the join type
- B. Partition-wise joins, partitions scanned, data skew and transfers between workers
- C. Only index availability
- D. The log buffer size

> [!success]- Answer
> **B.** Partitioning helps when Oracle can prune partitions or join matching partitions locally. Redistribution and skew can still dominate execution time.

[[Oracle_Review_Scenarios#95. Why is a join of two 500-million-row tables slow?|Review topic 95]]

## 96. Remote aggregation

You need a small aggregate over 100 million rows in a remote database. Which plan minimizes network traffic?

- A. Send every row and aggregate locally
- B. Copy the entire table locally
- C. Aggregate remotely and send the result, considering `DRIVING_SITE` if needed
- D. Always use two-phase commit

> [!success]- Answer
> **C.** Check where aggregation actually occurs and how many bytes cross the link. Sending a small result can save most of the transfer cost.

[[Oracle_Review_Scenarios#96. Should you transfer 100 million remote rows?|Review topic 96]]
