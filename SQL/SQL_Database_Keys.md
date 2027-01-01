---
title: "Database Keys in SQL"
aliases:
  - "Database Keys"
  - "Types of Database Keys"
tags:
  - sql
  - databases
---

# Database Keys in SQL

A **key** identifies a row or connects it to a related row. Two students can share a name, so a query for that name may return several rows. A primary key such as `StudentID` identifies one student regardless of how the database stores or sorts those rows.

![[Pasted image 20261215150018.png|800]]

## From superkeys to primary keys

Suppose the `Students` table assigns every student a unique `StudentID`, roll number, and email address. All three fields are required.

1. A **superkey** is any set of columns guaranteed to identify a row uniquely. `(StudentID)`, `(StudentID, Email)`, and `(StudentID, Name, ContactNumber)` all qualify. The last two include redundant columns.
2. A **candidate key** is a minimal superkey. Removing any column breaks the guarantee. Here `StudentID`, `Roll No`, and `Email` are each candidates. Minimality applies to each candidate separately. A table can have both a one-column candidate and a two-column candidate.
3. The designer selects one candidate as the **primary key** (PK), for example `StudentID`. The database rejects duplicate identifiers and `NULL` in any primary key column. Two different IDs can still belong to duplicate student records unless other constraints prevent that.
4. Each remaining candidate is an **alternate key**. Enforce the uniqueness of `Email` and `Roll No` independently so either can still identify a student if the primary key changes.

Some authors call alternate keys **secondary keys**. Others use *secondary key* for a search field such as `Name` that can have an index and still contain duplicates.

## How constraints differ

| Key or constraint | Must be unique? | How it treats nulls | Number per table | Purpose |
| --- | --- | --- | --- | --- |
| Primary key | Yes | Every column is required | At most one | Main identifier and common reference target |
| `UNIQUE` constraint | Yes, subject to null handling | Depends on the database and column definitions | Many | Prevent duplicate values such as usernames |
| Candidate key | Yes | Every component must be present | Many | Minimal identifier eligible to be primary |
| Foreign key | No | Optional relationships can allow nulls | Many | Keep references valid |
| Superkey | Yes | Redundant columns can be nullable if a required subset identifies the row | Many | Identify rows even with extra columns |

If students can register before supplying an email address, `Email` alone can no longer identify every student. A nullable `UNIQUE` column can still prevent two students from registering the same address. Some systems allow only one null in a single-column unique key. PostgreSQL allows several by default and supports `UNIQUE NULLS NOT DISTINCT` to treat nulls as equal.

## How tables connect

A **foreign key** (FK) is a column or group of columns in a child table that references a primary key or another eligible unique key in the parent table. For example, `Orders.CustomerID` references `Customers.CustomerID`. Many orders can refer to one customer. An optional single-column reference can be `NULL`, but every supplied ID must match a customer when the constraint is checked. This is **referential integrity**.

A **composite key** (or *compound key*) uses two or more columns together. A junction table often combines two foreign keys into a composite primary key to represent a many-to-many relationship.

| StudentID | CourseID |
| --- | --- |
| 17 | 201 |
| 17 | 202 |
| 23 | 201 |

In `StudentCourse`, student `17` takes two courses and course `201` has two students. Neither column alone is unique. A primary key on `(StudentID, CourseID)` rejects a second `(17, 201)` while allowing all three rows above.

## Natural and surrogate identifiers

A **natural key** comes from business data. Examples include a Social Security number, an email address, or `(file_location, file_name)`. Each works only when the application can guarantee its presence and uniqueness.

A **surrogate key** is a generated identifier without business meaning, such as an auto-incrementing `UserID` or a universally unique identifier (UUID). Choose a stable surrogate when a natural identifier is long, mutable, or unreliable. That simplifies references and migrations because changing a user's email need not change every related row. Retain any business uniqueness rules separately.

### Generating IDs across nodes

A single auto-increment counter is convenient on one server. Writers on independent nodes may need to coordinate to use the same counter. Two other options are a universally unique lexicographically sortable identifier (ULID), which combines a timestamp with randomness, and a Snowflake-style ID, which typically combines a timestamp, a worker ID, and a sequence number. The latter requires distinct worker IDs and careful clock handling.

## When an index helps

Most database management systems create an index for a primary key. This lets a lookup find a matching row without scanning the entire table. See [[Database_Indexes|Database indexes]].

Check the referencing side separately. PostgreSQL does not automatically index `Orders.CustomerID` when you declare a foreign key. An index there can speed up joins, finding one customer's orders, and checking dependent rows when a customer is deleted or its key changes. Repeated full scans on large tables can take minutes. Check the query plan and existing indexes before adding another index, since every additional index costs space and write time.

## Temporal keys and historical records

A current balance answers a different question from a history of balances. A **bitemporal** design records two dimensions.

- **Valid time** describes when a fact held in the real world.
- **Transaction time** records when the database held that version of the fact.

An auditor might ask, “What did we believe the account balance was on June 1st, as recorded on June 5th?” A correction entered on June 7 should leave the June 5 answer reproducible.

SQL:2011 introduced temporal features for data that changes over time. In PostgreSQL 18, `PRIMARY KEY (account_id, valid_period WITHOUT OVERLAPS)` prevents overlapping validity ranges for the same account. The constraint alone does not record transaction history. A bitemporal design must also preserve previous versions and their recording times. See [PostgreSQL 18 CREATE TABLE](https://www.postgresql.org/docs/18/sql-createtable.html).

## Audit trails and compliance

Stable identifiers let auditors trace a record back to its source. Financial applications can use composite keys to distinguish successive versions of a transaction. In healthcare, foreign keys can prevent records from pointing to nonexistent patients.

These controls can support audits under the General Data Protection Regulation (GDPR), the Health Insurance Portability and Accountability Act (HIPAA), the Payment Card Industry Data Security Standard (PCI DSS), and the Sarbanes–Oxley Act (SOX). A schema alone cannot establish compliance.

**Cryptographic keys** protect data. Their management involves secure generation, rotation, and services such as AWS Key Management Service (AWS KMS) or Azure Key Vault. Rotating an encryption key is a separate operation from changing the primary key of a row.
