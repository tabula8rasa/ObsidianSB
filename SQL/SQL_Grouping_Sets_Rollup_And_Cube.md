---
title: "GROUPING SETS, ROLLUP and CUBE in PostgreSQL"
aliases:
  - "Extended GROUP BY"
tags:
  - sql
  - postgresql
  - aggregation
---

# GROUPING SETS, ROLLUP and CUBE in PostgreSQL

Use **grouping sets** to calculate detail rows, subtotals and a grand total in one query. PostgreSQL defines the result as equivalent to combining separate grouped queries with `UNION ALL`.

## Start with one level of detail

Consider four rows in `sales`.

| region | product | amount |
| --- | --- | ---: |
| North | A | 10 |
| North | B | 20 |
| South | A | 15 |
| South | B | 5 |

```sql
SELECT region, product, SUM(amount)
FROM sales
GROUP BY region, product;
```

An ordinary `GROUP BY` produces one row per distinct region and product pair. Here that gives four rows.

## ROLLUP follows a hierarchy

`ROLLUP(a, b)` drops columns from the right, producing `(a, b)`, `(a)` and `()`. The empty set groups the whole table.

```sql
SELECT region, product, SUM(amount)
FROM sales
GROUP BY ROLLUP (region, product)
ORDER BY region, product;
```

| region | product | sum | Level |
| --- | --- | ---: | --- |
| North | A | 10 | Detail |
| North | B | 20 | Detail |
| North | `NULL` | 30 | North subtotal |
| South | A | 15 | Detail |
| South | B | 5 | Detail |
| South | `NULL` | 20 | South subtotal |
| `NULL` | `NULL` | 50 | Grand total |

Column order matters. For example, `ROLLUP(country, city)` gives city totals within each country, then country totals and the grand total.

## CUBE covers every combination

`CUBE(a, b)` produces `(a, b)`, `(a)`, `(b)` and `()`.

```sql
SELECT region, product, SUM(amount)
FROM sales
GROUP BY CUBE (region, product)
ORDER BY region, product;
```

The result includes all seven rows above plus two totals across regions.

| region | product | sum |
| --- | --- | ---: |
| `NULL` | A | 25 |
| `NULL` | B | 25 |

For country and city, this also groups matching city names across countries. Check whether that comparison makes sense for your data.

## GROUPING SETS selects the exact levels

List each grouping as you would in a separate `GROUP BY`. These four sets reproduce the two-column cube.

```sql
SELECT region, product, SUM(amount)
FROM sales
GROUP BY GROUPING SETS (
    (region, product),
    (region),
    (product),
    ()
)
ORDER BY region, product;
```

Omit `(product)` to keep only detail, region subtotals and the grand total. This gives the same groups as the earlier rollup.

```sql
SELECT region, product, SUM(amount)
FROM sales
GROUP BY GROUPING SETS (
    (region, product),
    (region),
    ()
);
```

## Distinguish stored NULLs from totals

PostgreSQL fills an omitted grouping column with `NULL`. The value alone cannot tell you whether a product was missing from the source row.

```sql
SELECT
    region,
    product,
    GROUPING(region)  AS g_region,
    GROUPING(product) AS g_product,
    SUM(amount)
FROM sales
GROUP BY ROLLUP(region, product);
```

| g_region | g_product | Meaning |
| ---: | ---: | --- |
| 0 | 0 | Both columns participate, even if a stored value is null |
| 0 | 1 | Regional subtotal across all products |
| 1 | 1 | Grand total |

Choose `GROUP BY` for a single level, `ROLLUP` for a hierarchy, `CUBE` for every combination and `GROUPING SETS` for a custom list.

## Sources

- [PostgreSQL table expressions and grouping sets](https://www.postgresql.org/docs/current/queries-table-expressions.html)
- [PostgreSQL SELECT and GROUP BY semantics](https://www.postgresql.org/docs/current/sql-select.html)
- [PostgreSQL 9.5 grouping operations](https://www.postgresql.org/docs/9.5/functions-aggregate.html)
