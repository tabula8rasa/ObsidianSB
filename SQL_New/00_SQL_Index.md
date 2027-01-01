---
title: "SQL and Database Notes"
aliases:
  - "SQL Index"
  - "SQL Reference"
tags:
  - sql
  - databases
---

# SQL and Database Notes

Start with data modeling for an overview, or go straight to the question you need to answer. Each note stands on its own.

## Data modeling and integrity

- [[Database_Classification_And_Evolution|Database models and their evolution]] — Which workloads shaped each model?
- [[SQL_Database_Keys|Database keys]] — Which columns identify a row, and how do other tables reference it?
- [[PostgreSQL_User_Defined_Types|User-defined types in PostgreSQL]] — How can prices, statuses and time intervals carry their own rules?
- [[PostgreSQL_Exclusion_Constraints|Deferrable exclusion constraints]] — How can two bookings move without leaving an overlap?

## Queries and data changes

- [[SQL_LEAST_And_GREATEST|LEAST and GREATEST]] — Compare values within a row or set a price floor.
- [[PostgreSQL_Lateral_Joins|LATERAL joins]] — Find the latest order or the two largest orders for each customer.
- [[SQL_Grouping_Sets_Rollup_And_Cube|GROUPING SETS, ROLLUP and CUBE]] — Calculate regional subtotals and a grand total together.
- [[PostgreSQL_Upsert|Upserts with ON CONFLICT]] — Skip a duplicate or update the existing row.
- [[PostgreSQL_Data_Modifying_CTEs|Data-modifying common table expressions]] — Pass changed rows to an audit log or archive.

## Indexes and search

- [[Database_Indexes|Database indexes]] — Choose an index and check the execution plan.
- [[SQL_Unique_Indexes_With_Soft_Delete|Uniqueness after soft deletion]] — Let a new user reuse a deleted account's email address.
- [[Inverted_Index|Inverted index]] — Build a term lookup in Python and combine search results.

## Transactions and concurrency

- [[SQL_Transaction_Isolation|Transaction isolation]] — Identify anomalies and compare isolation levels.
- [[Database_Lock_Types|Database lock types]] — Distinguish lock modes from the size of the resource being locked.
- [[PostgreSQL_Select_For_Update|SELECT FOR UPDATE]] — Coordinate concurrent changes to existing rows.
- [[PostgreSQL_Advisory_Locks|PostgreSQL advisory locks]] — Coordinate work using an application-defined key.
- [[SQL_Transaction_Error_Handling|Transaction error handling]] — Decide when a retry is safe.

## PostgreSQL storage and maintenance

- [[PostgreSQL_Bloat|Table and index bloat]] — Understand why files can stay large after rows are deleted.
- [[PostgreSQL_Bloat_Case_Study|Reducing bloat at Avito]] — Follow the investigation from a nightly archive job to a change in the workload.

## Greenplum data loading

- [[Greenplum_gpfdist|gpfdist]] — Stream records from a file server to multiple segments.
- [[Greenplum_PXF|Platform Extension Framework]] — Assign external fragments to readers and distribute rows to their destination.
