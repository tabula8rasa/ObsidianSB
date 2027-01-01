---
title: "LEAST and GREATEST in SQL"
aliases:
  - "Row-wise Minimum and Maximum"
tags:
  - sql
---

# LEAST and GREATEST in SQL

`LEAST` returns the smallest of several expressions in one row. `GREATEST` returns the largest. Use the aggregates `MIN` and `MAX` to compare values across rows.

```sql
SELECT
    LEAST(10, 25, 5) AS min_value,
    GREATEST(10, 25, 5) AS max_value;
```

| min_value | max_value |
| --- | --- |
| 5 | 25 |

## Compare columns

```sql
LEAST(column_name_1, column_name_2, ...)
GREATEST(column_name_1, column_name_2, ...)
```

For each product, compare the store price with the online price.

```sql
SELECT
    product_name,
    LEAST(store_price, online_price) AS lowest_price,
    GREATEST(store_price, online_price) AS highest_price
FROM products;
```

The same comparison works for dates. Each document contributes its own pair of timestamps.

```sql
SELECT
    LEAST(created_at, updated_at) AS earlier_date,
    GREATEST(created_at, updated_at) AS later_date
FROM documents;
```

## Set an upper or lower bound

Cap a discount at 50 by choosing the smaller value.

```sql
SELECT LEAST(discount, 50)
FROM products;
```

Set a price floor of 100 by choosing the larger value.

```sql
SELECT GREATEST(price, 100)
FROM products;
```

## Decide how to handle missing values

PostgreSQL ignores `NULL` arguments when at least one argument has a value. If all arguments are `NULL`, the result is `NULL`.

```sql
SELECT GREATEST(10, NULL, 20);
-- 20
```

Some database systems return `NULL` whenever any argument is `NULL`. If a missing price means zero in your application, make that rule explicit with `COALESCE`.

```sql
SELECT GREATEST(
    COALESCE(price_1, 0),
    COALESCE(price_2, 0)
);
```
