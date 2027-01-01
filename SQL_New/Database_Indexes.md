---
title: "Database Indexes"
aliases:
  - "Индексы в БД"
  - "SQL Indexing"
tags:
  - sql
  - databases
  - indexing
  - postgresql
---

# Database Indexes

A **database index** gives the database a way to locate rows by key. For example, an index on `users(email)` can take a lookup for `ivan@example.com` straight to the matching row, saving a scan of every user.

## Contents

- **How indexes work** · [[#Keys and row locations|Row lookups]] · [[#Index families]] · [[#B-tree lookups]] · [[#Bitmap and hash indexes]] · [[#Specialized PostgreSQL indexes]]
- **Design** · [[#Clustered and nonclustered indexes|Clustering]] · [[#Index definitions]] · [[#Selectivity and locality]] · [[#How the optimizer chooses a plan|Plan selection]]
- **Queries** · [[#Reading EXPLAIN]] · [[#Six SQL examples]] · [[#Composite indexes and the leftmost prefix|Composite keys]] · [[#Text search]] · [[#Joins and foreign keys]] · [[#Ordering, grouping and aggregates|Ordering and aggregation]] · [[#NULL keys]]
- **Operations** · [[#Writes and maintenance]] · [[#Partitioning]] · [[#PostgreSQL tools]] · [[#MySQL InnoDB]] · [[#Oracle]]
- **Practice** · [[#Ten common mistakes]] · [[#Choosing an index]] · [[#Seven query patterns]] · [[#Comparing plans]] · [[#A hundred million orders]] · [[#Removing an index]]
- **Review** · [[#Interview questions]] · [[#Index definition templates]] · [[#Quick reference]]

## Keys and row locations

A typical secondary index stores a **key** drawn from one or more columns and a **row locator**. Depending on the engine, the locator can be a physical address, a row or tuple identifier (`RID`, `ROWID`, `TID`), or the primary key. The table stores the rows separately. In a clustered index, the leaf level holds the row data itself.

### Two ways to find a user

1. In a **full table scan** (PostgreSQL `Seq Scan`), the engine reads table pages in sequence, checks each row against the predicate, and returns the matches.
2. In an **index lookup**, it finds the email key, obtains the locator, and fetches the corresponding row if necessary.

A single matching email favors a lookup on a large table. A small table or a query returning most rows can favor a scan. Repeated jumps from index to table can cost more than one sequential pass.

Indexes can speed up `WHERE`, `JOIN`, ranges, prefix searches, `ORDER BY`, `GROUP BY`, `DISTINCT`, and sometimes `MIN` and `MAX`. Each index needs storage and maintenance. An index that rarely helps reads can still add work to every insert and many updates and deletes.

## Index families

| Question | Options |
| --- | --- |
| How are keys organized or searched? | B-tree, bitmap, hash, GiST, GIN, BRIN, R-tree, specialized full-text and spatial indexes |
| Which keys and rows are present? | Unique or nonunique, single-column or composite, expression-based, partial |
| What order and extra data are available? | Ascending or descending, reverse key, covering for a particular query |
| Where are the rows? | Clustered or nonclustered |

These properties can overlap. A unique composite B-tree can also cover a particular query.

## B-tree lookups

A **B-tree** is a balanced search tree. Its root and internal nodes divide keys into ranges. The leaf entries follow key order. A page can hold many keys, so even large indexes often need only three or four levels.

To find `salary = 100000`, the engine starts at the root, chooses the range containing `100000`, and follows the relevant child at each level. At the leaf it finds the key and the locators for matching rows. To read a range, it can continue through adjacent entries.

This makes B-trees a common default for `=`, `>`, `<`, `>=`, `<=`, `BETWEEN`, `IN`, sorting, and extrema. A known prefix such as `LIKE 'abc%'` can also define a range with compatible comparison rules.

A search for a common `gender` value may still touch most pages. A suffix such as `LIKE '%abc'` provides no starting key. A different expression in `WHERE` may require an expression index, and frequent changes to the indexed value raise maintenance costs.

## Bitmap and hash indexes

### Bitmap indexes

A bitmap records membership for each distinct value. A bit of `1` marks a matching row and `0` marks a nonmatch.

| Row | gender |
| --- | --- |
| 1 | M |
| 2 | F |
| 3 | M |
| 4 | F |

Reading in row order gives `1010` for `M` and `0101` for `F`. A database can combine bitmaps with `AND` and `OR` before fetching rows.

This suits low-cardinality dimensions in data warehouses and online analytical processing (OLAP). In online transaction processing (OLTP), frequent inserts, updates, or deletes can cause contention because changing one row may require locking and modifying a bitmap segment covering many rows.

### Hash indexes

The engine hashes the key and uses the hash to find candidate entries. This supports exact equality.

```sql
WHERE id = 100
```

Hash order gives no useful ordering for the following query, `BETWEEN`, or prefix matching with `LIKE 'abc%'`.

```sql
WHERE id > 100
ORDER BY id
```

## Specialized PostgreSQL indexes

### GIN

A **Generalized Inverted Index (GIN)** indexes the elements of a composite value. Think of a document as the *item* and its words as *keys*. A query can find documents containing specific words.

Each distinct key maps to a posting list of row identifiers or a tree of postings. One row can appear under several keys. Storing the key once saves space when it occurs in many rows.

An operator class defines how to extract keys from items and query conditions and how to decide whether a set of matching keys satisfies a query. This lets a domain expert add support for a data type without redesigning the index access method. GiST shares this extensibility.

GIN supports arrays, binary JSON (`jsonb`), full-text search using `tsvector`, and containment operators. For example, index the tags of each document.

```sql
CREATE INDEX idx_docs_tags_gin ON documents USING gin(tags);
```

This query finds documents whose tag array contains `postgres`.

```sql
SELECT *
FROM documents
WHERE tags @> ARRAY['postgres'];
```

### GiST

The **Generalized Search Tree (GiST)** framework supports spatial data, ranges, full-text search, and custom operators. A booking period stored as a range can use a GiST index for overlap searches.

```sql
CREATE INDEX idx_rooms_period_gist
ON bookings USING gist(period);
```

### BRIN

A **Block Range Index (BRIN)** stores summaries for groups of pages. It can skip page ranges whose summaries rule out a match. This keeps the index small even for huge tables.

Time series, logs, events, and append-only data often arrive in roughly timestamp order.

```text
created_at
2026-01-01
2026-01-01
2026-01-02
2026-01-02
...
```

With this layout, a date filter can exclude many page ranges. Randomly scattered dates make the summaries less useful.

```sql
CREATE INDEX idx_events_created_at_brin
ON events USING brin(created_at);
```

## Clustered and nonclustered indexes

A **clustered index** organizes the rows by key. Nearby keys tend to occupy nearby pages, which helps range scans. A table generally has one such organization. In MySQL InnoDB, an explicitly declared primary key determines it.

A **nonclustered index** stores keys and locators separately. Several such indexes can coexist while the underlying table keeps its own layout.

## Index definitions

### Unique

A unique index rejects duplicate keys according to the engine's equality and null rules. Common examples include email addresses, login names, and external business identifiers.

```sql
CREATE UNIQUE INDEX idx_users_email ON users(email);
```

Sometimes integrity alone justifies the index. A unique constraint can provide the same lookup benefit.

```sql
ALTER TABLE users
ADD CONSTRAINT uq_users_email UNIQUE(email);
```

### Composite

A composite index has multiple key columns. Their order determines which groups of entries are adjacent.

```sql
CREATE INDEX idx_orders_user_status_created
ON orders(user_id, status, created_at);
```

### Partial

A partial index includes only rows satisfying its predicate.

```sql
CREATE INDEX idx_orders_active
ON orders(user_id)
WHERE status = 'active';
```

If active orders form a small subset, this index takes less space and requires less maintenance. The query must imply the index predicate for the optimizer to use it safely.

### Covering

An index **covers** a query when it supplies every required column. PostgreSQL can store extra values as payload with `INCLUDE`.

```sql
CREATE INDEX idx_orders_user_created_include
ON orders(user_id, created_at)
INCLUDE (amount, status);
```

Here `user_id` locates the entries. The index also supplies all three selected columns, making an index-only scan possible.

```sql
SELECT created_at, amount, status
FROM orders
WHERE user_id = 10;
```

### Functional and expression indexes

An expression index stores a computed key when the entry is built or updated.

```sql
create index on table_name((id + 3));
```

The following predicate can use the stored result.

```sql
where id + 3 = 5
```

For a case-insensitive email comparison, index the result of `LOWER`.

```sql
CREATE INDEX idx_users_lower_email
ON users(LOWER(email));
```

The expression matches this query.

```sql
SELECT *
FROM users
WHERE LOWER(email) = 'test@example.com';
```

The raw email comparison generally needs a different search key.

```sql
SELECT *
FROM users
WHERE email = 'test@example.com';
```

### Descending and reverse keys

A descending index specifies decreasing key order.

```sql
CREATE INDEX idx_orders_created_desc
ON orders(created_at DESC);
```

Many B-trees also support backward scans. Explicit directions are particularly useful for composite keys with mixed sort directions.

An Oracle **reverse key index** reverses the bytes of key values to spread sequential inserts across leaves. This can reduce contention at the right edge of the tree at the cost of ordinary key range scans.

## Selectivity and locality

**Column cardinality** counts distinct values. An identifier or email usually has high cardinality. A two-value `gender` column or a five-value `status` column has low cardinality.

A **highly selective predicate** leaves few rows. This equality might return one.

```sql
WHERE email = 'a@b.com'
```

If 90% of rows are active, the next predicate eliminates only 10%.

```sql
WHERE status = 'active'
```

A rare status can still be highly selective. Check the distribution of actual values.

The **clustering factor** describes how closely table layout follows index order. A range that visits adjacent rows can reuse pages. Scattered rows require many more random reads.

## How the optimizer chooses a plan

SQL describes the requested result. The optimizer estimates the cost of competing ways to produce it. It considers table size, distinct counts, value distribution, expected matches, sequential and random read costs, sorting, joins, available indexes, and statistics.

| An index is promising when… | A scan may win when… |
| --- | --- |
| A large table yields few rows. | The table is small or most rows qualify. |
| A frequent filter, join, range, or sort matches the leading keys. | The key order, expression, or leading wildcard prevents a narrow lookup. |
| Comparisons use compatible types and current statistics describe the data. | An implicit conversion changes the column expression or stale estimates distort the cost. |
| The index is compact and frequently used. | Bloat raises read costs or maintenance outweighs the read savings. |

### Parameter sniffing and generic plans

The same parameterized query may favor an index for a rare value and a scan for a common one. With parameter sniffing, a plan chosen for an earlier parameter can be reused for a different value. A generic plan can lack information about the specific value altogether. Test both common and rare parameters.

## Reading EXPLAIN

Terminology varies by engine. A **seek** usually means a point or narrow range lookup. An **index scan** can traverse part or all of an index. A **full table scan** reads the table. PostgreSQL uses these plan nodes.

### Seq Scan

```sql
EXPLAIN SELECT * FROM users WHERE age = 30;
```

One possible plan reads the whole table and checks the filter for each row.

```text
Seq Scan on users  (cost=0.00..4312.00 rows=100 width=64)
  Filter: (age = 30)
```

### Index Scan

The index condition narrows the search. The engine then fetches rows from the table.

```text
Index Scan using idx_users_age on users  (cost=0.29..121.00 rows=100 width=64)
  Index Cond: (age = 30)
```

### Index Only Scan

The index supplies the requested values. PostgreSQL may still visit table pages to verify visibility.

```text
Index Only Scan using idx_users_age_include on users
  Index Cond: (age = 30)
```

### Bitmap Index Scan and Bitmap Heap Scan

```text
Bitmap Heap Scan on users
  Recheck Cond: (status = 'active')
  -> Bitmap Index Scan on idx_users_status
       Index Cond: (status = 'active')
```

The first step builds a temporary bitmap of candidate row locations. The second visits heap pages in batches and rechecks conditions as needed. This often suits an intermediate number of matches. PostgreSQL can build the bitmap from a regular B-tree.

### Sort and join nodes

A separate `Sort` orders rows when the chosen path cannot deliver the requested order. For a `Nested Loop`, an index can make repeated inner lookups cheap. A `Merge Join` can use ordered inputs. A `Hash Join` builds a hash table and can be attractive for larger inputs.

## Six SQL examples

Treat the examples as independent patterns. Some reuse index names or assume extra columns.

### 1. Find a user by email

```sql
CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,
    email TEXT NOT NULL,
    full_name TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX idx_users_email ON users(email);
```

```sql
SELECT *
FROM users
WHERE email = 'ivan@example.com';
```

The email key has high cardinality. An equality lookup returns at most one row because the index is unique.

### 2. Find paid orders

```sql
CREATE TABLE orders (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    status TEXT NOT NULL,
    amount NUMERIC(12,2),
    created_at TIMESTAMP NOT NULL
);

CREATE INDEX idx_orders_status ON orders(status);
```

```sql
SELECT *
FROM orders
WHERE status = 'paid';
```

If 85% of orders are paid, reading the table sequentially may be cheaper than following all the matching entries.

### 3. List one user's paid orders by date

```sql
CREATE INDEX idx_orders_user_status_created
ON orders(user_id, status, created_at);
```

```sql
SELECT *
FROM orders
WHERE user_id = 10
  AND status = 'paid'
ORDER BY created_at;
```

The first two equalities identify a group. Within that group, entries already follow creation time.

### 4. Ignore email case

```sql
CREATE INDEX idx_users_lower_email
ON users(LOWER(email));
```

```sql
SELECT *
FROM users
WHERE LOWER(email) = 'ivan@example.com';
```

Both the index and the predicate use the same normalization.

### 5. Find open orders

```sql
CREATE INDEX idx_orders_open_user
ON orders(user_id)
WHERE status IN ('new', 'processing');
```

This works well when the application often opens a user's new and processing orders together.

### 6. Show the latest 20 orders

```sql
CREATE INDEX idx_orders_user_created_include
ON orders(user_id, created_at DESC)
INCLUDE (status, amount);
```

```sql
SELECT created_at, status, amount
FROM orders
WHERE user_id = 10
ORDER BY created_at DESC
LIMIT 20;
```

The engine can find the user, read the entries newest first, and stop after 20 matches. Both `status` and `amount` are available in the index.

## Composite indexes and the leftmost prefix

```sql
CREATE INDEX idx_t_a_b_c ON t(a, b, c);
```

A B-tree orders keys by `a`, then by `b` within each `a`, then by `c` within each pair. The following fragments each exploit that order.

```sql
WHERE a = ...
WHERE a = ... AND b = ...
WHERE a = ... AND b = ... AND c = ...
WHERE a = ... ORDER BY b
WHERE a = ... AND b > ...
```

Without a constraint on `a`, matching values can be scattered across many groups.

```sql
WHERE b = ...
WHERE c = ...
WHERE b = ... AND c = ...
```

An engine may still scan the index or use a skip scan. **Choose the leading columns for the queries that run most often.**

### Equality, range, and sort order

A useful starting order is equality columns, a range column, remaining sort keys, then payload columns. Verify ordering separately when a range spans multiple groups.

```sql
SELECT *
FROM orders
WHERE user_id = 10
  AND status = 'paid'
  AND created_at >= '2026-01-01'
ORDER BY created_at DESC;
```

Here the timestamp bounds the range and supplies the sort order.

```text
(user_id, status, created_at DESC)
```

Consider the following key.

```text
(a, b, c)
```

```sql
WHERE a = 10 AND b > 5 AND c = 7
```

The equality on `a` and range on `b` identify a contiguous part of the tree. The engine may check `c` in the index, but `c = 7` generally cannot narrow that entire span to one smaller interval.

With a fixed `a`, entries already follow `b`, so this query can stop early.

```sql
WHERE a = ?
ORDER BY b
LIMIT 10
```

```text
(a, b)
```

### One composite index or several single-column indexes?

For a frequent lookup with both predicates, start with one composite key.

```sql
WHERE a = ? AND b = ?
```

```text
(a, b)
```

Some engines combine separate indexes on `a` and `b` using bitmaps or similar mechanisms. In transactional workloads a direct lookup often costs less. Separate indexes may still serve independent searches.

```sql
SELECT *
FROM orders
WHERE user_id = 10 AND status = 'paid';
```

These separate indexes each locate a broader group.

```text
(user_id)
(status)
```

This composite key locates the paid orders of one user directly.

```text
(user_id, status)
```

## Text search

### Prefixes and wildcards

A B-tree can find the start of a known prefix when the collation and operator class support prefix matching.

```sql
WHERE name LIKE 'Иван%'
```

A leading wildcard removes that starting point.

```sql
WHERE name LIKE '%ван'
WHERE name LIKE '%ва%'
```

### Case-insensitive prefixes

An ordinary PostgreSQL B-tree often offers little help for `ILIKE`. For a normalized prefix search, index the lowercase expression and use it in the predicate. Depending on the locale, a pattern operator class may also be necessary.

```sql
CREATE INDEX idx_users_lower_name
ON users(LOWER(name));
```

```sql
SELECT *
FROM users
WHERE LOWER(name) LIKE 'иван%';
```

### Substrings and fuzzy matches

The PostgreSQL `pg_trgm` extension indexes trigrams, sequences of three characters. It can accelerate substring searches with `LIKE` and `ILIKE` as well as similarity searches.

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE INDEX idx_users_name_trgm
ON users USING gin(name gin_trgm_ops);
```

```sql
SELECT *
FROM users
WHERE name ILIKE '%ван%';
```

### Full-text search

For word searches in long documents, use full-text search with the same language configuration in the index and query. This example searches Russian text.

```sql
CREATE INDEX idx_docs_fts
ON documents USING gin(to_tsvector('russian', body));
```

```sql
SELECT *
FROM documents
WHERE to_tsvector('russian', body) @@ plainto_tsquery('russian', 'индексы базы данных');
```

## Joins and foreign keys

```sql
SELECT o.id, u.email
FROM orders o
JOIN users u ON u.id = o.user_id
WHERE o.created_at >= '2026-01-01';
```

Check these candidate keys first.

```text
users(id)         -- usually already indexed as the primary key
orders(user_id)
orders(created_at)
```

A date-first index can help when the engine starts from recent orders.

```sql
CREATE INDEX idx_orders_created_user
ON orders(created_at, user_id);
```

A user-first index can help when looking up a date range for each user.

```sql
CREATE INDEX idx_orders_user_created
ON orders(user_id, created_at);
```

The actual join order and selectivity determine which performs better. A primary key usually has an index. Some engines, including PostgreSQL, leave indexing the referencing foreign key to the designer.

```sql
CREATE TABLE orders (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id)
);
```

Consider the following index if you often join orders to users, list a user's orders, delete users, or change the parent key. The last two operations may need to locate all referencing rows.

```sql
CREATE INDEX idx_orders_user_id ON orders(user_id);
```

## Ordering, grouping and aggregates

### ORDER BY

```sql
CREATE INDEX idx_orders_user_created_desc
ON orders(user_id, created_at DESC);
```

```sql
SELECT *
FROM orders
WHERE user_id = 10
ORDER BY created_at DESC
LIMIT 50;
```

Matching the filter and required order lets the engine stop after 50 rows without a separate sort.

### GROUP BY

```sql
SELECT user_id, COUNT(*)
FROM orders
GROUP BY user_id;
```

An index on `user_id` can feed adjacent rows to a grouped aggregate. For large inputs the optimizer may prefer a scan and hash aggregation.

### DISTINCT

```sql
SELECT DISTINCT status
FROM orders;
```

A narrow index on `status` can cost less to read than a large table and can supply equal values together.

### MIN and MAX

A B-tree starting with `created_at` can expose both ends of the timestamp range.

```sql
SELECT MIN(created_at) FROM orders;
SELECT MAX(created_at) FROM orders;
```

For the latest order of one user, put the user first.

```sql
SELECT MAX(created_at)
FROM orders
WHERE user_id = 10;
```

Either key order below can work when backward scans are available.

```text
(user_id, created_at)
```

```text
(user_id, created_at DESC)
```

## NULL keys

```sql
WHERE column IS NULL
```

| Engine | Can the predicate use a B-tree? |
| --- | --- |
| Oracle | A conventional B-tree omits rows where every key component is null. A single-column key therefore lacks the required entries. |
| PostgreSQL | B-trees store nulls and support `IS NULL` lookups. |
| MySQL InnoDB | Nullable indexed columns can support searches for nulls. |

Check the actual plan for frequent `IS NULL` and `IS NOT NULL` filters. The fraction of matching rows still matters.

## Writes and maintenance

| Operation | Work the database must account for |
| --- | --- |
| `INSERT` | Store the row and add entries to all applicable indexes. |
| `UPDATE` | A changed key usually requires retiring the old entry and adding a new one. |
| `DELETE` | Retire the row and its index entries. Physical cleanup can happen later. |

Ten applicable indexes can mean ten index insertions per row. During a bulk load, building secondary indexes after loading may be faster than maintaining them one row at a time. Keep required integrity checks in place.

### PostgreSQL HOT updates

A **heap-only tuple (HOT) update** can reuse existing index entries when the new version fits on the same heap page and the change affects no columns requiring new index entries. Avoid unnecessary indexes on frequently modified fields.

### Bloat and fillfactor

Dead entries, fragmentation after updates, and uneven page occupancy can inflate an index. Check the cause before choosing maintenance.

- PostgreSQL `VACUUM` helps reclaim space for reuse. `REINDEX` rebuilds an index. Table rewrites such as `VACUUM FULL` or tools such as `pg_repack` have different locking and space requirements.
- Oracle supports rebuilding an index.
- MySQL offers table rebuilds through operations such as `OPTIMIZE TABLE` or `ALTER TABLE`, depending on the engine.

Where supported, **fillfactor** reserves free page space. This can reduce page splits when new keys land in the middle of an existing range.

### Insert hot spots

Monotonically increasing keys such as `id = 1, 2, 3, 4...` or increasing `created_at` timestamps direct inserts to the right edge of an ascending B-tree. Many concurrent writers can contend for the same pages.

Options include an Oracle reverse key index, distributed keys, random universally unique identifiers (UUIDs), sharding, and changes to write distribution. Test page fill settings against the actual pattern. Random UUIDs can reduce locality and increase fragmentation. Wide primary keys also enlarge InnoDB secondary indexes.

## Partitioning

Partitioning splits a large table into manageable parts by range, list, or hash. Monthly event partitions simplify retention and maintenance and can speed up time-based searches.

```sql
WHERE created_at >= '2026-03-01'
  AND created_at < '2026-04-01'
```

With monthly range partitioning, the engine can prune everything outside March 2026. An index can still locate individual rows within the remaining partition.

## PostgreSQL tools

PostgreSQL provides B-tree, hash, GiST, space-partitioned GiST (SP-GiST), GIN, and BRIN. Consider BRIN for large append-only tables with correlated values and `pg_trgm` for substring and fuzzy searches.

### Covering, partial, and expression indexes

Use `INCLUDE` to carry selected values.

```sql
CREATE INDEX idx_orders_user_include
ON orders(user_id)
INCLUDE (amount, status);
```

Under multiversion concurrency control (MVCC), PostgreSQL checks whether the row is visible to the transaction. The **visibility map** marks heap pages whose rows are visible to all relevant snapshots. An index-only scan may still fetch from the heap on other pages.

Use a partial index for rows that have not been soft-deleted.

```sql
CREATE INDEX idx_active_users
ON users(id)
WHERE deleted_at IS NULL;
```

Index a normalized value for expression-based searches.

```sql
CREATE INDEX idx_lower_email
ON users(LOWER(email));
```

### Measure the plan

```sql
EXPLAIN ANALYZE
SELECT *
FROM orders
WHERE user_id = 10;
```

Inspect `actual time`, `rows`, and `loops`. Compare estimated and actual row counts. Look for sorts, sequential scans, and nested loops repeated over large inputs. `EXPLAIN ANALYZE` executes the statement.

### Inspect index definitions

In `psql`, describe the table.

```text
\d orders
```

Alternatively, query the catalog.

```sql
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'orders';
```

### Check index sizes

Two of the joined relations expose `relname`. Use `pg_class.relname` for the index name and `pg_stat_user_indexes.relname` for the table name.

```sql
SELECT
    pg_class.relname AS index_name,
    pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
JOIN pg_index USING (indexrelid)
JOIN pg_class ON pg_class.oid = indexrelid
WHERE schemaname = 'public';
```

### Check index usage

```sql
SELECT
    relname AS table_name,
    indexrelname AS index_name,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

A low scan count warrants investigation. Check when statistics were reset and whether a rare operation or integrity constraint depends on the index.

## MySQL InnoDB

### Clustered primary key

Secondary entries store the secondary key and the primary key. A lookup often finds the primary key in the secondary index, then uses it to retrieve the row from the clustered index. A shorter primary key keeps secondary entries smaller.

### Prefix indexes

MySQL can index the first part of a string.

```sql
CREATE INDEX idx_email_prefix ON users(email(20));
```

The shorter key saves space. Check whether the first 20 characters still distinguish enough addresses.

### MySQL EXPLAIN

```sql
EXPLAIN SELECT * FROM users WHERE email = 'a@b.com';
```

Compare `possible_keys` with the chosen `key`. Check `type`, estimated `rows`, and `Extra`. Access types `const`, `ref`, and `range` can signal efficient access. Investigate `ALL`, a full table scan, when few rows should match.

## Oracle

Oracle supports general-purpose B-trees and bitmap indexes for analytical filters in a data warehouse. Reverse key indexes can relieve contention from sequential inserts. Remember the all-null key omission in ordinary B-trees.

A function-based index can support uppercase comparisons.

```sql
CREATE INDEX idx_users_upper_name ON users(UPPER(name));
```

Display the estimated plan with `DBMS_XPLAN`.

```sql
EXPLAIN PLAN FOR
SELECT * FROM users WHERE id = 10;

SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY);
```

## Ten common mistakes

### 1. Indexing every column

The optimizer uses only the paths needed for a query. All indexes consume space and require maintenance.
### 2. Ignoring query shape

Ask which filters, joins, and sorts involve `created_at` before indexing it.
### 3. Choosing the wrong leading key

The order below is a weak fit when almost every query filters by `user_id` alone.

```text
(status, user_id)
```

### 4. Assuming low-cardinality columns always help

Check the frequency of the specific values requested for columns like these.

```text
status
gender
is_deleted
active_flag
```

### 5. Applying a function to an ordinary index key

This predicate often prevents a direct range lookup on `created_at`.

```sql
WHERE DATE(created_at) = '2026-03-27'
```

A half-open interval keeps the original column available for comparison.

```sql
WHERE created_at >= '2026-03-27'
  AND created_at <  '2026-03-28'
```

### 6. Ignoring implicit casts

Binding a string for a `BIGINT` identifier can change the plan, especially if the engine converts the indexed column.
### 7. Leaving statistics stale

Poor row estimates can lead to expensive scans or join strategies.
### 8. Skipping measurements

Compare `EXPLAIN ANALYZE` results before and after the change.
### 9. Overlooking foreign keys

Joins and changes to parent rows may repeatedly scan the child table.
### 10. Duplicating indexes

The second key below supports many searches served by the first. Check workload, ordering, width, and uniqueness before treating either as redundant.

```text
(a)
(a, b)
```

## Choosing an index

1. **Read the query.** Identify columns in `WHERE`, `JOIN`, `ORDER BY`, `GROUP BY`, and `SELECT`. Look for `LIMIT`.
2. **Classify operations.** Separate equality, ranges (`>`, `<`, `BETWEEN`), `IN` lists, prefix searches, sorting, and joins.
3. **Estimate matches.** Check the expected count and fraction of rows, popular values, and skew.
4. **Order the columns.** Start with equality keys, then consider range and sort keys. Add payload only where it helps.
5. **Consider a partial index.** If 95% of queries concern active rows, a small index restricted to those rows may serve most reads.
6. **Measure before and after.** Compare actual execution time and reads as well as plan nodes.

### Before creating the index

- [ ] Which real query am I speeding up?
- [ ] How important is it?
- [ ] How many rows does the table hold?
- [ ] What percentage usually matches?
- [ ] Which columns appear in `WHERE`?
- [ ] Which joins are involved?
- [ ] Is there an `ORDER BY`?
- [ ] Is there a `LIMIT`?
- [ ] Which columns must the result return?
- [ ] Would a partial index work?
- [ ] Does a function prevent a lookup?
- [ ] Is there already a similar index?
- [ ] How much will write costs increase?
- [ ] Have I checked `EXPLAIN ANALYZE`?

## Seven query patterns

### 1. A user's event feed

```sql
SELECT id, created_at, event_type
FROM events
WHERE user_id = 42
ORDER BY created_at DESC
LIMIT 100;
```

```sql
CREATE INDEX idx_events_user_created_desc
ON events(user_id, created_at DESC)
INCLUDE (event_type);
```

The key finds user 42 and supplies newest-first order. The scan can stop after 100 rows. The index contains `event_type`, though retrieving `id` still requires the table in PostgreSQL.

### 2. Active tasks by assignee

```sql
SELECT id, title, priority, due_date
FROM tasks
WHERE assignee_id = 100
  AND status IN ('new', 'in_progress')
ORDER BY due_date;
```

```sql
CREATE INDEX idx_tasks_active_assignee_due
ON tasks(assignee_id, due_date)
INCLUDE (title, priority)
WHERE status IN ('new', 'in_progress');
```

The partial predicate restricts entries to the two active statuses. Within each assignee, tasks follow due-date order.

### 3. Recent orders joined to users

```sql
SELECT o.id, o.amount, u.email
FROM orders o
JOIN users u ON u.id = o.user_id
WHERE o.created_at >= now() - interval '7 days';
```

```sql
CREATE INDEX idx_orders_created_user
ON orders(created_at, user_id);

CREATE UNIQUE INDEX idx_users_email ON users(email);
```

Assume a primary key on `users(id)`. The date-first index supports the recent-orders filter. The separate email index enforces uniqueness and does not supply the join key.

### 4. Case-insensitive email lookup

```sql
SELECT *
FROM users
WHERE LOWER(email) = LOWER('Test@Example.com');
```

```sql
CREATE INDEX idx_users_lower_email
ON users(LOWER(email));
```

Both sides of the comparison use lowercase values.

### 5. A day of logs

```sql
SELECT *
FROM logs
WHERE created_at >= '2026-03-01'
  AND created_at <  '2026-03-02';
```

For a large append-only table ordered approximately by time, try BRIN.

```sql
CREATE INDEX idx_logs_created_brin
ON logs USING brin(created_at);
```

A B-tree may be faster for short ranges with tight latency requirements.

### 6. JSONB containment in PostgreSQL

```sql
SELECT *
FROM orders
WHERE payload @> '{"status":"paid"}';
```

```sql
CREATE INDEX idx_orders_payload_gin
ON orders USING gin(payload);
```

GIN can locate documents containing the requested status.

### 7. A substring in a customer name

```sql
SELECT *
FROM customers
WHERE full_name ILIKE '%иван%';
```

PostgreSQL can use a trigram index even with the leading wildcard.

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE INDEX idx_customers_name_trgm
ON customers USING gin(full_name gin_trgm_ops);
```

## Comparing plans

### Before adding the index

```sql
EXPLAIN ANALYZE
SELECT *
FROM orders
WHERE user_id = 100
ORDER BY created_at DESC
LIMIT 20;
```

Suppose the plan performs these operations in sequence.

```text
Seq Scan on orders
  Filter: (user_id = 100)
Sort
Limit
```

The engine reads the entire table and separately sorts the matching rows.

### After adding the index

```sql
CREATE INDEX idx_orders_user_created_desc
ON orders(user_id, created_at DESC);
```

Run the same query again. A possible plan is shown below.

```text
Limit
  -> Index Scan using idx_orders_user_created_desc on orders
       Index Cond: (user_id = 100)
```

The scan starts at the user's newest orders and can stop at the limit. No separate sort or full table scan is necessary.

### What counts as an improvement?

Check whether elapsed time, rows examined, and blocks read fell. Use `EXPLAIN (ANALYZE, BUFFERS)` for block counts in PostgreSQL. Look for the disappearance of `Sort` and `Seq Scan`, then check other important queries and write costs for regressions.

## A hundred million orders

A frequent query on a table of 100 million orders requests one user's latest 50 orders from the last 30 days.

```sql
SELECT id, created_at, amount, status
FROM orders
WHERE user_id = 12345
  AND created_at >= now() - interval '30 days'
ORDER BY created_at DESC
LIMIT 50;
```

The user filter is an equality. The creation timestamp sets both the range and the required order. The small limit rewards a path that can stop early.

```sql
CREATE INDEX idx_orders_user_created_desc
ON orders(user_id, created_at DESC)
INCLUDE (amount, status);
```

The index supplies `amount` and `status` as payload. PostgreSQL still needs `id` from the heap because it is absent from this definition. If full coverage matters, measure the cost of including it too.

```sql
EXPLAIN ANALYZE
SELECT id, created_at, amount, status
FROM orders
WHERE user_id = 12345
  AND created_at >= now() - interval '30 days'
ORDER BY created_at DESC
LIMIT 50;
```

Look for few reads, no full scan or separate sort, and a limit reached quickly.

## Removing an index

Investigate a large index with few scans, substantial write overhead, no measurable read benefit, or a wider index that serves the same queries.

> [!warning] Dropping an index removes an access path
> Review a representative workload, infrequent jobs, and any uniqueness or constraint dependencies before running this command.

```sql
DROP INDEX idx_name;
```

## Interview questions

### How does an index speed up a search?

It maps keys to rows. An ordered or specialized structure can locate a few matches without testing every row.

### What does an index cost?

Storage, maintenance, and extra work for inserts, updates, and deletes. A poorly matched index may go unused or lead to an expensive plan.

### How do clustered and nonclustered indexes differ?

A clustered index organizes the rows by key. A nonclustered index stores keys and row locators separately. A table has only one underlying row organization, so it generally has one clustered index.

### What makes a B-tree versatile?

Its balanced structure keeps lookup paths short. Ordered keys support equality, ranges, sorting, and compatible prefix searches.

### Why might the optimizer skip an index?

Check table size, the proportion of rows needed, statistics, column functions, data types, key order, and parameter values. The optimizer may estimate a lower cost for a scan.

### How do selectivity and cardinality differ?

Column cardinality counts distinct values. A highly selective condition returns few rows. Even a two-value column can have one very rare value.

### Why does composite key order matter?

In `(a, b, c)`, entries are grouped first by `a`. Fixing `a` makes conditions on `b` and then `c` more effective.

### What are covering, partial, and functional indexes?

A covering index provides every column needed by a query. A partial index stores rows satisfying a `WHERE` predicate. A functional index stores a computed value such as `LOWER(email)`.

### Why is a B-tree a poor match for a substring?

With `LIKE '%abc%'`, the unknown prefix leaves no narrow starting range in key order.

### Why do warehouses use bitmap indexes?

They combine low-cardinality filters efficiently. Frequent transactional writes can contend over shared bitmap segments.

### When are there too many indexes?

When the extra maintenance on writes outweighs the benefit to reads. Frequently modified tables with many rarely used indexes deserve attention.

### Should foreign keys be indexed?

Often, especially for repeated joins and checks during parent updates or deletes. Check existing indexes first.

### How do Index Scan and Index Only Scan differ?

An index scan retrieves table rows after finding keys. An index-only scan obtains values from the index and may still need visibility checks in the table.

### What is BRIN?

A compact index summarizing page ranges. It works best when physical row order correlates with the indexed values.

### How would you investigate a slow query?

“I would inspect `EXPLAIN ANALYZE`, check selectivity, sorts, join strategy, and statistics, then decide whether to change an index, rewrite the query, or consider partitioning.”

## Index definition templates

These data definition language (DDL) examples are independent. Replace the placeholder names before use.

### Ordinary B-tree

```sql
CREATE INDEX idx_name ON table_name(column_name);
```

### Unique

```sql
CREATE UNIQUE INDEX idx_name ON table_name(column_name);
```

### Composite

```sql
CREATE INDEX idx_name ON table_name(col1, col2, col3);
```

### Partial

```sql
CREATE INDEX idx_name ON table_name(col1)
WHERE status = 'active';
```

### Functional

```sql
CREATE INDEX idx_name ON table_name(LOWER(email));
```

### PostgreSQL INCLUDE

```sql
CREATE INDEX idx_name ON table_name(col1, col2) INCLUDE (col3, col4);
```

### GIN for JSONB

```sql
CREATE INDEX idx_name ON table_name USING gin(payload);
```

### BRIN

```sql
CREATE INDEX idx_name ON table_name USING brin(created_at);
```

## Quick reference

- **Start with a frequent query.** A B-tree is a useful first candidate for equality, ranges, ordered results, and compatible prefixes such as `LIKE 'abc%'`.
- **Estimate how many rows match.** Cardinality, skew, and physical locality determine how much reading an index can save.
- **Choose leading keys deliberately.** Try equality first, then range and ordering. Include payload only if the read savings justify its cost.
- **Check exceptions.** Leading wildcards, functions, and implicit conversions can prevent lookups. Consider expression and partial indexes and check foreign keys.
- **Know the engine.** PostgreSQL offers GIN, GiST, BRIN, `INCLUDE`, and `pg_trgm`. InnoDB clusters by primary key. Oracle supports bitmap and reverse key indexes and omits all-null keys from ordinary B-trees.
- **Measure the trade-off.** Compare `EXPLAIN` and `EXPLAIN ANALYZE` results, then weigh faster reads against storage and write costs.
