---
title: "Oracle Nulls, Dates and Data Types"
aliases:
  - "Oracle NULL and NLS rules"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Nulls, Dates and Data Types

Test empty strings, partial keys and date conversions before migrating data. A PostgreSQL row that passes a uniqueness check can fail the same check in Oracle.

[[00_Oracle_Index|Oracle interview guide]]

## 24. Empty strings in VARCHAR2

Oracle treats a zero-length `VARCHAR2` string as `NULL`. PostgreSQL distinguishes `''` from `NULL`. In Oracle, use `IS NULL` to find missing values.

[[Oracle_Quiz_Types#24. Empty strings|Try question 24]]

## 25. DATE includes time

Oracle `DATE` stores time through whole seconds. Equality with `DATE '2026-02-01'` matches midnight. To include the entire day, use a range starting at that date and ending just before `DATE '2026-02-02'`.

[[Oracle_Quiz_Types#25. Date precision|Try question 25]]

## 26. Concatenation with NULL

```sql
-- PostgreSQL
SELECT 'abc' || NULL;
-- NULL

-- Oracle
SELECT 'abc' || NULL FROM dual;
-- 'abc'
```

A missing component can change a composite key or the input to a hash during migration. Specify how to represent nulls and delimit fields before concatenating them.

[[Oracle_Quiz_Types#26. Concatenation|Try question 26]]

## 27. Composite UNIQUE constraints

With `UNIQUE(a, b)`, Oracle rejects a repeated partial key when the populated components match.

| Insert twice | PostgreSQL default | Oracle |
| --- | --- | --- |
| `(1, NULL)` | Allowed | Rejected |
| `(NULL, NULL)` | Allowed | Allowed |
| `(1, 2)` | Rejected | Rejected |

Check partial duplicates before migration. PostgreSQL 15 and later also offer `NULLS NOT DISTINCT`, which changes the default comparison.

[[Oracle_Quiz_Types#27. Composite uniqueness|Try question 27]]

## 28. Implicit conversion and session settings

For a date column, `WHERE created_at >= '01-02-2026'` relies on National Language Support (NLS) settings. A session can interpret the literal as January 2 or February 1, or reject it.

| Session parameter | Controls |
| --- | --- |
| `NLS_DATE_FORMAT` | Default date format |
| `NLS_TIMESTAMP_FORMAT` | Default timestamp format |
| `NLS_NUMERIC_CHARACTERS` | Decimal and group separators |
| `NLS_DATE_LANGUAGE` | Month and day names |

Use typed literals for dates and timestamps.

```sql
WHERE created_at >= DATE '2026-02-01'
```

```sql
WHERE created_at >= TIMESTAMP '2026-02-01 12:30:00'
```

Check whether the column uses `TIMESTAMP WITH TIME ZONE` or `TIMESTAMP WITH LOCAL TIME ZONE`. The latter displays values in the session time zone. Implicit conversions can break loads or interfere with index access.

[[Oracle_Quiz_Types#28. Date conversions|Try question 28]]

## 29. VARCHAR2 byte and character limits

`VARCHAR2(100 BYTE)` counts bytes, while `VARCHAR2(100 CHAR)` counts characters. In UTF-8, 100 Cyrillic characters can exceed the first limit.

For SQL `VARCHAR2`, `MAX_STRING_SIZE = STANDARD` allows up to 4000 bytes and `EXTENDED` up to 32767 bytes. Check the byte ceiling even with character semantics when migrating PostgreSQL `TEXT`.

[[Oracle_Quiz_Types#29. Bytes and characters|Try question 29]]

## 30. NUMBER and binary floating point

`NUMBER(p,s)` specifies decimal precision and scale. Unconstrained `NUMBER` can hold fractions, while `NUMBER(38,0)` rounds to an integer. Check both precision and scale when migrating `NUMERIC` values or large IDs. `BINARY_FLOAT` and `BINARY_DOUBLE` use binary floating point.

[[Oracle_Quiz_Types#30. Numeric precision|Try question 30]]
