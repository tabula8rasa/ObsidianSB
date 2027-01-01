---
title: "Deferrable Exclusion Constraints in PostgreSQL"
aliases:
  - "EXCLUDE and DEFERRABLE"
tags:
  - sql
  - postgresql
  - constraints
---

# Deferrable Exclusion Constraints in PostgreSQL

**EXCLUDE** defines which pairs of rows conflict. **DEFERRABLE** lets a transaction postpone checking that rule. Together they let you move two adjacent room bookings even if the first change briefly overlaps the second booking.

## Define the conflict

An exclusion constraint rejects a pair of rows when **every specified comparison is true**. At least one comparison must yield `FALSE` or `NULL` for the pair to pass.

For a reservation, compare room identifiers with `=` and time ranges with the overlap operator `&&`. Overlapping bookings in different rooms pass. So do adjacent bookings in the same room.

Use this pattern inside a table definition.

```sql
CONSTRAINT constraint_name
EXCLUDE USING gist (
    expression1 WITH operator1,
    expression2 WITH operator2
)
DEFERRABLE
INITIALLY IMMEDIATE
```

PostgreSQL creates the backing index automatically. Each operator needs a compatible operator class for the chosen index method. Generalized Search Tree (GiST) indexes are common. Space-partitioned GiST (SP-GiST) also supports suitable cases. Generalized Inverted Index (GIN) cannot enforce this constraint.

## Choose when to check

| Declaration | Default timing | Can this transaction defer it? |
| --- | --- | --- |
| `NOT DEFERRABLE` | Immediate, the default | No |
| `DEFERRABLE INITIALLY IMMEDIATE` | At the end of each statement | Yes |
| `DEFERRABLE INITIALLY DEFERRED` | At commit | Already deferred |

`SET CONSTRAINTS` changes the timing within the transaction. PostgreSQL supports deferral for `UNIQUE`, `PRIMARY KEY`, `EXCLUDE` and foreign keys (`REFERENCES`). It always checks `CHECK` and `NOT NULL` immediately.

## Prevent overlapping room bookings

The `btree_gist` extension supplies GiST support for equality on the text column alongside the built-in [[PostgreSQL_User_Defined_Types#Represent intervals with a range|timestamp range]] operator.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE room_reservation (
    id     bigint generated always as identity primary key,
    room   text    not null,
    during tsrange not null,
    CONSTRAINT room_reservation_no_overlap
        EXCLUDE USING gist (
            room   WITH =,
            during WITH &&
        )
        DEFERRABLE
        INITIALLY IMMEDIATE
);
```

Start with an empty table so the generated IDs are 1 and 2.

```sql
INSERT INTO room_reservation (room, during) VALUES
('A', '[2026-03-24 10:00, 2026-03-24 11:00)'),
('A', '[2026-03-24 11:00, 2026-03-24 12:00)');
```

The first interval excludes its upper endpoint. The second begins exactly there, so the bookings can share the boundary at 11:00.

| ID | Original interval | Requested interval |
| ---: | --- | --- |
| 1 | `[10:00,11:00)` | `[11:00,12:00)` |
| 2 | `[11:00,12:00)` | `[12:00,13:00)` |

With immediate checking, moving booking 1 first fails because booking 2 still occupies that hour. Defer the named constraint for these two updates.

```sql
BEGIN;

SET CONSTRAINTS room_reservation_no_overlap DEFERRED;

UPDATE room_reservation
SET during = '[2026-03-24 11:00, 2026-03-24 12:00)'
WHERE id = 1;

UPDATE room_reservation
SET during = '[2026-03-24 12:00, 2026-03-24 13:00)'
WHERE id = 2;

COMMIT;
```

After the first statement both bookings occupy the same hour. The second statement moves booking 2 out of the way. At commit PostgreSQL checks both bookings and accepts the final schedule. If the overlap remained, the commit would fail.

## Choose between EXCLUDE and UNIQUE

Prefer `UNIQUE` for ordinary equality checks. It is usually faster. Use `EXCLUDE` for range or geometric overlap, or when combining several operators. The [btree_gist example](https://www.postgresql.org/docs/current/btree-gist.html) combines equality and inequality.

```sql
CREATE TABLE zoo (
  cage   integer,
  animal text,
  EXCLUDE USING gist (cage WITH =, animal WITH <>)
);
```

Two zebras in the same cage pass because the two species labels are equal, so the inequality test fails. A zebra and a lion in that cage would satisfy both comparisons and conflict.

> [!warning] Conflict handling
> An exclusion constraint cannot arbitrate `ON CONFLICT DO UPDATE`. Deferrable constraints cannot serve as arbiters for [[PostgreSQL_Upsert|INSERT ... ON CONFLICT]].

## Sources

- [PostgreSQL constraint rules](https://www.postgresql.org/docs/current/ddl-constraints.html)
- [CREATE TABLE and constraint timing](https://www.postgresql.org/docs/current/sql-createtable.html)
- [Range types and reservation examples](https://www.postgresql.org/docs/current/rangetypes.html)
