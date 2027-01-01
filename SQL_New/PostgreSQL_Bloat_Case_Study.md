---
title: "Reducing PostgreSQL Bloat at Avito"
aliases:
  - "PostgreSQL Bloat Case Study"
tags:
  - postgresql
  - databases
  - indexes
  - bloat
---

# Reducing PostgreSQL Bloat at Avito

Avito reclaimed about half the disk space on a PostgreSQL server while keeping its shipment service available. The team copied live rows into replacement tables, kept them current with triggers and switched table names during low traffic.

This case study summarizes [Avito's account on Habr](https://habr.com/ru/companies/avito/articles/1023610/). For the underlying storage model, see [[PostgreSQL_Bloat|Table and Index Bloat in PostgreSQL]].

## Why the service slowed down

Delivery order pages loaded slowly, the service had intermittent outages and customers struggled to create orders. The investigation identified several contributing factors. Traffic had grown, queries took longer, connections were under pressure and the nightly archive moved records into cold storage before deleting them from the active PostgreSQL database. Those deletes aggravated table and index bloat.

The team considered `VACUUM FULL`, `CLUSTER`, `pg_repack` and `pgcompacttable`. Depending on the tool, extended exclusive locks, downtime risk, limited disk space or lack of support from the database administrators ruled it out.

Copying live rows left the old table's unused space behind. The replacement B-tree indexes could still develop bloat during the copy, so the team also planned to rebuild them after the switch.

## 1. Capture writes while the copy runs

![[Pasted image 20260709140715.png]]

The team created a replacement table, called `table_replica` in the examples. At time $T$, row triggers on the source began propagating subsequent writes to the replacement in the same transaction.

- An insert or update uses an [[PostgreSQL_Upsert|upsert]]. If the row already exists, `ON CONFLICT (id) DO UPDATE` updates its fields.
- A delete removes the corresponding row by its previous ID.

> [!note] Reading the SQL examples
> These are templates from the case study. Replace the source table placeholder `table` and expand the omitted fields marked with `...` before testing. The examples assume stable IDs and a unique key on the replacement table's `id`.

```sql
-- Insert the row or update the existing copy.
CREATE OR REPLACE FUNCTION upsert_table_replica()
    RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO table_replica (id, field_1, ...)
    VALUES (NEW.id, NEW.field_1, ...)
    ON CONFLICT (id)
        DO UPDATE SET
            field_1 = EXCLUDED.field_1,
            ...;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_upsert_table
    AFTER INSERT OR UPDATE ON table
    FOR EACH ROW
EXECUTE FUNCTION upsert_table_replica();

-- Remove the corresponding copy by ID.
CREATE OR REPLACE FUNCTION delete_table_replica()
    RETURNS TRIGGER AS $$
BEGIN
    DELETE FROM table_replica
    WHERE id = OLD.id;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_delete_table
    AFTER DELETE ON table
    FOR EACH ROW
EXECUTE FUNCTION delete_table_replica();
```

Each trigger adds work to the original write. The additional statements acquire the usual write locks. In Avito's design, distinct source rows mapped to distinct replacement rows, so their triggers did not all contend for a single target row. The team attributed no extra service delay to that particular form of lock contention.

## 2. Copy existing rows in batches

![[Pasted image 20260709141808.png]]

A custom copy function used common table expressions (CTEs) to select a batch, insert it and record progress. The caller repeated the function until it returned `true`, indicating an empty batch.

1. Select IDs in ascending order above `last_id` and below the exclusive upper bound `max_id`. Lock the selected rows with `FOR UPDATE` so a conflicting write waits during the copy.
2. Insert the batch with `ON CONFLICT (id) DO NOTHING`. A trigger may already have copied a more recent version.
3. Advance `last_id` to the largest ID in the batch. If the batch is empty, `COALESCE` preserves the previous offset.

> [!warning] Check the progress table and bounds before testing
> The original template reads from `dup_id` and writes to `dup_ids`. The example below uses `dup_id` consistently for a single progress row. The strict upper bound excludes `max_id` itself. The opening statement drops any existing function with this signature.

```sql
DROP FUNCTION IF EXISTS copy_rows_from_table(size integer);
CREATE OR REPLACE FUNCTION copy_rows_from_table(size integer)
RETURNS bool AS $$
DECLARE
    all_duplicated bool;
BEGIN
    WITH batch AS (
        SELECT ...
        FROM table AS ts
        WHERE ts.id > (SELECT last_id FROM dup_id)
          AND ts.id < (SELECT max_id FROM dup_id)
        ORDER BY ts.id ASC
        LIMIT size
        FOR UPDATE
    ), duplicated AS (
        INSERT INTO table_replica
        SELECT ... FROM batch
        ON CONFLICT (id) DO NOTHING
    ), duplication_offset AS (
        UPDATE dup_id
        SET last_id = COALESCE((SELECT max(id) FROM batch), last_id)
    )
    SELECT count(*)::integer = 0 AS all_done
    INTO all_duplicated
    FROM batch;

    RETURN all_duplicated;
END;
$$ LANGUAGE plpgsql;
```

## 3. Prepare dependencies and rehearse the switch

After installing triggers and running the copy, the team verified that the replacement contained current data and rehearsed the switch in a test environment.

**Foreign keys follow the original table object through a rename.** Without intervention, new writes would reach the replacement while referencing tables still checked the old rows. That mismatch could cause write failures. The team handled foreign keys before switching and scheduled their removal for low traffic because it briefly required exclusive locks on both tables.

Autovacuum could delay acquisition of the required locks. The team considered temporarily disabling it during critical operations.

## 4. Swap the tables

During low traffic, the team renamed the source to a temporary name and gave the replacement the original name. These renames require an `ACCESS EXCLUSIVE` lock.

The sequence generating IDs could still belong to a column of the old table. The team had to transfer that ownership to the replacement column before safely dropping the old table, or the old dependency could block cleanup or remove a sequence still in use.

## 5. Rebuild indexes and review unused ones

The team ran `REINDEX` after the swap to address B-tree bloat created during copying. Rebuilding indexes generated enough writes to degrade service. In this workload, `CONCURRENTLY` did not resolve the write pressure. The team had to budget for limits on write input/output operations per second (WIOPS).

In `pg_stat_user_indexes`, zero values for all three counters — `idx_scan`, `idx_tup_read` and `idx_tup_fetch` — identified candidates for removal. Before dropping an index, the team checked when it was created, why it was idle, whether a future workload might need it and whether replicas used it.

## Reported results

The project took about three months. After working through foreign keys, index rebuilds and unused indexes, the team applied the process to the remaining target tables with partial automation.

| Measure | Result reported by Avito |
| --- | ---: |
| Server disk space reclaimed | About 50% |
| Search success rate | About 99.99% |
| Order creation success rate | 100% |
| Share of time the service responded without errors | 99.99% |

The team reported no downtime during the migration and no recurrence of the same incident over the period described.

## How the archive schedule changed

Bloat tends to accumulate gradually. Even a table with more than 50% bloat may still satisfy performance targets. The team resumed archiving after cleanup and spread the work over a longer window to reduce load spikes.

The authors proposed two rules of thumb for their bulk transfers and deletes.

1. **Try larger batches before shortening the interval.** Processing 1,000 rows every two seconds gives the same average rate as processing 500 every second, with half as many batches.
2. **Spread extra work over more time.** The authors preferred moving three million rows over eight hours to moving them over three hours.

As a future improvement, the authors proposed copying the data once into a partitioned table, checking it and switching tables. Automating partition creation and cleanup of empty partitions could reduce the need for repeated whole-table migrations.
