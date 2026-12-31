---
title: "Oracle Quiz on Data Types and Nulls"
aliases:
  - "Oracle Data Types and Nulls Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Data Types and Nulls

Predict which values survive a move from PostgreSQL to Oracle. Watch for nulls, character lengths and National Language Support (NLS) settings.

[[00_Oracle_Index|Oracle interview guide]]

## 24. Empty strings

Does `SELECT 1 FROM dual WHERE '' IS NULL` return a row?

- A. Yes, Oracle treats the empty string as null
- B. No, the empty string is non-null
- C. No, the query fails
- D. It depends on `NLS_COMP`

> [!success]- Answer
> **A.** Oracle treats an empty `VARCHAR2` string as null. PostgreSQL distinguishes `''` from `NULL`.

[[Oracle_Review_Types#24. Empty strings in VARCHAR2|Review topic 24]]

## 25. Date precision

What does an Oracle `DATE` store?

- A. Only the date, as in PostgreSQL
- B. Only the time
- C. Date and time including fractional seconds
- D. Date and time through whole seconds

> [!success]- Answer
> **D.** `DATE` stores whole seconds. Use `TIMESTAMP` for fractional seconds.

[[Oracle_Review_Types#25. DATE includes time|Review topic 25]]

## 26. Concatenation

What does `'abc' || NULL` return in PostgreSQL and Oracle?

- A. Both return `NULL`
- B. PostgreSQL returns `NULL` and Oracle returns `'abc'`
- C. PostgreSQL returns `'abc'` and Oracle returns `NULL`
- D. Both return `'abc'`

> [!success]- Answer
> **B.** Oracle keeps the non-null operand. This changes transformations, composite keys and strings used as hash inputs.

[[Oracle_Review_Types#26. Concatenation with NULL|Review topic 26]]

## 27. Composite uniqueness

With a default `UNIQUE (a, b)` constraint, what happens when you insert `(1, NULL)` twice?

- A. Both accept the duplicate
- B. Both reject it
- C. PostgreSQL accepts it and Oracle rejects it
- D. PostgreSQL rejects it and Oracle accepts it

> [!success]- Answer
> **C.** Both allow repeated `(NULL, NULL)` and reject repeated `(1, 2)`. Oracle checks the non-null part of a partially null key. PostgreSQL 15+ can opt into `NULLS NOT DISTINCT`.

[[Oracle_Review_Types#27. Composite UNIQUE constraints|Review topic 27]]

## 28. Date conversions

Which choice avoids relying on `NLS_DATE_FORMAT` in a date predicate?

- A. Use `DATE '2026-02-01'`
- B. Compare with `'01-02-2026'`
- C. Apply `TO_CHAR` without a format to the date column
- D. Rely on client settings

> [!success]- Answer
> **A.** A typed literal has a fixed format. For timestamps use `TIMESTAMP '2026-02-01 12:30:00'`. Wrapping a date column in `TO_CHAR` can also prevent an ordinary index range scan.

[[Oracle_Review_Types#28. Implicit conversion and session settings|Review topic 28]]

## 29. Bytes and characters

Will 100 Cyrillic letters encoded in UTF-8 fit in `VARCHAR2(100 BYTE)`?

- A. Always
- B. Only with `MAX_STRING_SIZE = EXTENDED`
- C. Yes, 100 characters occupy 100 bytes
- D. No, each Cyrillic letter takes multiple bytes

> [!success]- Answer
> **D.** `VARCHAR2(100 CHAR)` counts characters. The overall SQL byte ceiling under `MAX_STRING_SIZE` is 4,000 for `STANDARD` or 32,767 for `EXTENDED`. Neither setting enlarges a declared 100-byte limit.

[[Oracle_Review_Types#29. VARCHAR2 byte and character limits|Review topic 29]]

## 30. Numeric precision

How does bare `NUMBER` differ from `NUMBER(38,0)`?

- A. They are identical
- B. `NUMBER` stores fractions and `NUMBER(38,0)` stores whole numbers
- C. Only `NUMBER(38,0)` stores fractions
- D. `NUMBER` uses binary floating point

> [!success]- Answer
> **B.** Scale zero rounds input to whole numbers. `BINARY_FLOAT` and `BINARY_DOUBLE` use binary floating point. Check precision when migrating `NUMERIC` values or large IDs.

[[Oracle_Review_Types#30. NUMBER and binary floating point|Review topic 30]]
