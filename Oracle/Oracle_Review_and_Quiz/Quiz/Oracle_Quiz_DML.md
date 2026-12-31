---
title: "Oracle Quiz on Data Changes and Query Syntax"
aliases:
  - "Oracle Data Changes and Query Syntax Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Data Changes and Query Syntax

Choose Oracle syntax for data manipulation language (DML) statements, joins and reports. Assume Oracle 19c unless a question specifies another release.

[[00_Oracle_Index|Oracle interview guide]]

## 11. Generated IDs

Which Oracle 12c+ declaration generates IDs like PostgreSQL’s `serial`?

- A. `id SERIAL`
- B. `id AUTO_INCREMENT`
- C. `id NUMBER DEFAULT nextval('seq')`
- D. `id NUMBER GENERATED AS IDENTITY`

> [!success]- Answer
> **D.** An identity column generates values automatically. A separate sequence also works via `seq.NEXTVAL`.

[[Oracle_Review_DML#11. Sequences and identity columns|Review topic 11]]

## 12. Column types

Which statement about Oracle 19c is true?

- A. SQL `BOOLEAN` columns arrived with 23ai
- B. `TEXT` is the standard long string type
- C. `INT` is a native four-byte type unrelated to `NUMBER`
- D. SQL has supported `BOOLEAN` since 12c

> [!success]- Answer
> **A.** Use `VARCHAR2` or a character large object (`CLOB`) for text. `INT` maps to `NUMBER(38,0)`. PL/SQL supported booleans before SQL did.

[[Oracle_Review_DML#12. Mapping text, integers and booleans|Review topic 12]]

## 13. Joined updates

How can you port a PostgreSQL `UPDATE ... FROM` to Oracle 19c?

- A. `UPDATE t SET ... FROM s WHERE ...`
- B. `UPDATE t JOIN s ON ... SET ...`
- C. Use `MERGE` or a correlated subquery
- D. Only via a PL/SQL loop

> [!success]- Answer
> **C.** Oracle 19c lacks direct `UPDATE ... FROM` syntax. With a correlated scalar subquery, use `WHERE EXISTS` if unmatched rows should stay unchanged.

[[Oracle_Review_DML#13. Updating from another table|Review topic 13]]

## 14. Upserts

Which Oracle statement handles an insert-or-update operation like `INSERT ... ON CONFLICT`?

- A. `INSERT ... ON DUPLICATE KEY UPDATE`
- B. `INSERT OR REPLACE`
- C. `UPSERT INTO`
- D. `MERGE INTO ... USING ... WHEN MATCHED / NOT MATCHED`

> [!success]- Answer
> **D.** `MERGE` chooses the action based on the join condition. Define a unique source match for each target row.

[[Oracle_Review_DML#14. Upserts with MERGE|Review topic 14]]

## 15. Table aliases

Which table alias is valid in Oracle 19c?

- A. `FROM orders AS o`
- B. `FROM orders o`
- C. `FROM orders = o`
- D. `FROM orders (o)`

> [!success]- Answer
> **B.** Put the alias directly after the table name. Column aliases may use `AS`.

[[Oracle_Review_DML#15. Table aliases|Review topic 15]]

## 16. Identifier case

How does Oracle store the unquoted identifier `Orders`?

- A. `ORDERS`
- B. `orders`
- C. `Orders`
- D. It depends on `NLS_LANGUAGE`

> [!success]- Answer
> **A.** Oracle folds unquoted identifiers to uppercase. PostgreSQL folds them to lowercase.

[[Oracle_Review_DML#16. Identifier case|Review topic 16]]

## 17. Legacy joins

What does `a.id = b.id(+)` mean?

- A. `INNER JOIN`
- B. `RIGHT OUTER JOIN`
- C. `FULL OUTER JOIN`
- D. A left outer join preserving `a` even when `b` has no match

> [!success]- Answer
> **D.** Legacy Oracle SQL puts `(+)` on the optional side. The equivalent join is `a LEFT JOIN b ON a.id = b.id`.

[[Oracle_Review_DML#17. Legacy outer joins|Review topic 17]]

## 18. Reshaping rows

What does `PIVOT` do?

- A. Turns columns into rows
- B. Combines two query results
- C. Aggregates rows into separate columns for selected values
- D. Partitions a table

> [!success]- Answer
> **C.** `UNPIVOT` rotates columns back into rows. Aggregation can discard detail, so the original rows may be impossible to reconstruct.

[[Oracle_Review_DML#18. PIVOT and UNPIVOT|Review topic 18]]

## 19. Ranking and aggregation

What does `MAX(sal) KEEP (DENSE_RANK FIRST ORDER BY hire_date)` do?

- A. Keeps the current transaction open
- B. Aggregates only rows ranked first by `hire_date`
- C. Fixes the execution plan
- D. Sorts the output by `sal`

> [!success]- Answer
> **B.** If two employees share the earliest hire date, the higher salary wins. This can replace a separate window-function step.

[[Oracle_Review_DML#19. KEEP and DENSE_RANK|Review topic 19]]

## 20. Flashback Query

What does `SELECT * FROM t AS OF TIMESTAMP (SYSTIMESTAMP - INTERVAL '10' MINUTE)` do?

- A. Reads the table as it was ten minutes ago
- B. Locks the table for ten minutes
- C. Physically rolls back the table by ten minutes
- D. Returns only rows changed in the last ten minutes

> [!success]- Answer
> **A.** Flashback Query reads historical data if sufficient history is available. The current table stays unchanged.

[[Oracle_Review_DML#20. Flashback Query|Review topic 20]]
