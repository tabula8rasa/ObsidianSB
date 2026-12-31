---
title: "Oracle Interview Guide"
aliases:
  - "Oracle Interview Questions"
  - "Oracle Hints and Tests"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Interview Guide

Each of the 96 questions has a matching review topic. To practise, choose a quiz, explain your choice aloud, then expand the answer. Follow the review link for a worked example or a caveat.

## Review and practise by topic

| Questions | Topic | Notes | Quiz |
| --- | --- | --- | --- |
| 1–10 | Query syntax, row limits, hierarchies and dates | [[Oracle_Review_SQL\|Review]] | [[Oracle_Quiz_SQL\|Quiz]] |
| 11–20 | Identifiers, joins, MERGE and Flashback Query | [[Oracle_Review_DML\|Review]] | [[Oracle_Quiz_DML\|Quiz]] |
| 21–23 | Multitable inserts, JSON and pattern matching | [[Oracle_Review_Transformations\|Review]] | [[Oracle_Quiz_Transformations\|Quiz]] |
| 24–30 | Data types, nulls and session settings | [[Oracle_Review_Types\|Review]] | [[Oracle_Quiz_Types\|Quiz]] |
| 31–36 | Commits, isolation and row locks | [[Oracle_Review_Transactions\|Review]] | [[Oracle_Quiz_Transactions\|Quiz]] |
| 37–45 | Storage, temporary tables, constraints and sequences | [[Oracle_Review_Objects\|Review]] | [[Oracle_Quiz_Objects\|Quiz]] |
| 46–56 | Optimizer hints, execution plans and indexes | [[Oracle_Review_Optimizer\|Review]] | [[Oracle_Quiz_Optimizer\|Quiz]] |
| 57–64 | Parallel execution, partition pruning and memory | [[Oracle_Review_Parallelism\|Review]] | [[Oracle_Quiz_Parallelism\|Quiz]] |
| 65–72 | Partition maintenance, data loads and replication | [[Oracle_Review_ETL\|Review]] | [[Oracle_Quiz_ETL\|Quiz]] |
| 73–79 | PL/SQL packages, bulk operations and privileges | [[Oracle_Review_PLSQL\|Review]] | [[Oracle_Quiz_PLSQL\|Quiz]] |
| 80–82 | Data dictionary and ORA error codes | [[Oracle_Review_Errors\|Review]] | [[Oracle_Quiz_Errors\|Quiz]] |
| 83–88 | Architecture, distributed queries and recovery | [[Oracle_Review_Architecture\|Review]] | [[Oracle_Quiz_Architecture\|Quiz]] |
| 89–96 | Interview scenarios | [[Oracle_Review_Scenarios\|Review]] | [[Oracle_Quiz_Scenarios\|Quiz]] |

## Foundations

- [[Oracle_Data_Storage|Data storage]] — Trace a row from a block to an extent, a segment and a datafile.
- [[Oracle_HWM|High water mark]] — Explain why deleting most rows can leave a full scan expensive.
- [[Oracle_MVCC|Multiversion concurrency control]] — Trace how a reader sees an earlier value after a concurrent update.
