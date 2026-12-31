---
title: "Oracle Quiz on SQL Transformations"
aliases:
  - "Oracle SQL Transformations Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on SQL Transformations

Choose the SQL feature that routes rows, expands JSON or recognizes a sequence of events.

[[00_Oracle_Index|Oracle interview guide]]

## 21. Multitable inserts

A source row satisfies two `WHEN` conditions. How do `INSERT ALL` and `INSERT FIRST` differ?

- A. `ALL` takes the first branch and `FIRST` takes both
- B. Both take only the first branch
- C. Both raise an error
- D. `ALL` takes both branches and `FIRST` takes the first match

> [!success]- Answer
> **D.** A single pass over the source can populate several tables. `FIRST` stops testing branches for that row after the first match.

[[Oracle_Review_Transformations#21. INSERT ALL and INSERT FIRST|Review topic 21]]

## 22. JSON arrays

Which Oracle function maps a JSON array to relational rows and columns?

- A. `JSON_VALUE`
- B. `JSON_EXISTS`
- C. `JSON_TABLE`
- D. `JSON_QUERY`

> [!success]- Answer
> **C.** `JSON_TABLE` maps elements to rows. `JSON_VALUE` extracts a scalar, `JSON_QUERY` returns a JSON fragment and `JSON_EXISTS` tests for a path match.

[[Oracle_Review_Transformations#22. SQL/JSON and JSON_TABLE|Review topic 22]]

## 23. Row patterns

Which clauses belong to `MATCH_RECOGNIZE`?

- A. `PIVOT`, `UNPIVOT`, `KEEP`
- B. `PATTERN`, `DEFINE`, `MEASURES`, `AFTER MATCH SKIP`
- C. `CONNECT BY`, `START WITH`
- D. `MODEL`, `RULES`

> [!success]- Answer
> **B.** Since 12c, these clauses let you identify event sequences, group events into sessions and detect state changes or transaction patterns.

[[Oracle_Review_Transformations#23. MATCH_RECOGNIZE|Review topic 23]]
