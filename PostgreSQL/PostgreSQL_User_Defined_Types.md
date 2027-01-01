---
title: "User-Defined Types in PostgreSQL"
aliases:
  - "Custom PostgreSQL Types"
tags:
  - sql
  - postgresql
  - data-types
---

# User-Defined Types in PostgreSQL

**User-defined types** give a name and a set of rules to values such as prices, order statuses, addresses and booking periods. PostgreSQL provides `CREATE DOMAIN` for constrained versions of an existing type and five forms of `CREATE TYPE` for other definitions.

## Reuse a check with a domain

```sql
CREATE DOMAIN positive_price AS numeric
CHECK (VALUE > 0);

CREATE TABLE products (
    id bigint,
    price positive_price
);
```

The `positive_price` domain retains the behavior of `numeric` and checks each value converted to the domain. A price of 10 passes. Zero and negative prices fail. A null price still passes this check, so declare the column `NOT NULL` if a price is required.

Use a domain when several tables share a rule. Other examples include `email_text` based on `text` and `rating_1_5` based on `integer`.

## Order a fixed set of labels with an enum

```sql
CREATE TYPE order_status AS ENUM ('new', 'paid', 'shipped', 'done');

CREATE TABLE orders (
    id bigint,
    status order_status
);
```

An **enumerated type** accepts a finite set of labels. Their declaration order defines comparisons.

```sql
SELECT *
FROM orders
WHERE status > 'new';
```

The query matches `paid`, `shipped` and `done`. The ordering follows the process stages even though `done` comes first alphabetically.

Enums work well for stable statuses, categories and access levels. A lookup table is often easier to maintain for frequently changing values. This is a design choice.

## Group fields with a composite type

A **composite type** defines a record with named, typed fields. Use it as a column type, function argument or return value.

```sql
CREATE TYPE address_t AS (
    city text,
    street text,
    house text
);

CREATE TABLE customers (
    id bigint,
    name text,
    address address_t
);
```

```sql
INSERT INTO customers
VALUES (1, 'Иван', ROW('Москва', 'Тверская', '10'));
```

Here one address contains a city, street and house number. PostgreSQL also creates a composite row type automatically for every table. Table constraints such as `CHECK` and `NOT NULL` apply to rows stored in the table. A standalone value of its row type does not inherit those checks.

## Represent intervals with a range

A range groups a span of values from a totally ordered subtype. Examples include time windows, prices, number intervals and levels. PostgreSQL supplies `int4range`, `numrange`, `tsrange`, `tstzrange` and `daterange`. You can define additional ranges. In PostgreSQL 14 and later, each range type has a corresponding multirange type.

```sql
CREATE TABLE reservation (
    room int,
    during tsrange
);

INSERT INTO reservation
VALUES (101, '[2026-03-24 10:00, 2026-03-24 11:00)');
```

Room 101 is booked from 10:00 inclusive to 11:00 exclusive. Use `@>` for containment, `&&` for overlap, `upper(...)` for the upper bound and `isempty(...)` to test for an empty range. See [[PostgreSQL_Exclusion_Constraints|preventing overlapping reservations]].

## Define a scalar type for an extension

A **base type** introduces a new scalar representation. Its definition requires input and output functions and can specify storage length, alignment and other behavior. This sketch assumes the functions already exist.

```sql
CREATE TYPE mytype (
    INPUT = mytype_in,
    OUTPUT = mytype_out
);
```

A **shell type** reserves a name so that functions can reference a type before its definition is complete. For example, an extension author can issue `CREATE TYPE mytype;` before defining the input and output functions. Shells support forward references for base and range types. Complete the definition before storing application data.

## Choose a type

| Requirement | Type |
| --- | --- |
| Apply a single rule to many columns | Domain |
| Restrict values to an ordered list | Enum |
| Pass related fields as one record | Composite |
| Compare intervals | Range |
| Implement custom storage and conversion | Base |
| Refer to an unfinished type | Shell |

PostgreSQL also supports arrays of user-defined types, including domains, enums, composites and ranges.

## Sources

- [CREATE TYPE](https://www.postgresql.org/docs/current/sql-createtype.html) and [CREATE TABLE](https://www.postgresql.org/docs/current/sql-createtable.html)
- [Domain types](https://www.postgresql.org/docs/current/domains.html) and [enumerated types](https://www.postgresql.org/docs/current/datatype-enum.html)
- [Composite types](https://www.postgresql.org/docs/current/rowtypes.html), [range types](https://www.postgresql.org/docs/current/rangetypes.html) and [arrays](https://www.postgresql.org/docs/current/arrays.html)
