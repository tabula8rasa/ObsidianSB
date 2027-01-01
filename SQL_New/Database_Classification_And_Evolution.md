---
title: "Database Classification and Evolution"
aliases:
  - "Types of Databases"
  - "History of Database Management Systems"
tags:
  - databases
  - sql
  - nosql
---

# Database Classification and Evolution

Choose a database by asking which operations must be fast and which rules must hold when data changes. An online store might use a relational database to record orders, a key-value store to retrieve sessions, and a column-oriented database to calculate yearly sales.

## Why database management systems emerged

Early applications often stored records in ordinary files. As files grew and more people edited them, each application had to solve the same problems. A **database management system** (DBMS) takes responsibility for disk storage, fast record retrieval, concurrent access, integrity checks, crash recovery, and access permissions.

A simplified history shows how those requirements changed.

1. Applications read and wrote individual files.
2. Early hierarchical and network databases organized records into trees and networks.
3. The relational model and Structured Query Language (SQL) separated queries from physical storage.
4. Enterprise systems used transactions to handle increasing volumes of everyday business operations.
5. Internet services needed to spread reads and writes across many servers. Specialized NoSQL systems became popular.
6. Distributed databases and analytical engines developed around different workloads.
7. Modern systems combine SQL, document storage, distributed execution, and analytics in different ways.

The categories overlap. A relational database can store documents, and a distributed database can support SQL transactions.

## How the relational model changed queries

In 1970, Edgar F. Codd proposed a relational model that let applications work with data independently of its physical arrangement. A database engine could change how it stored or retrieved records without forcing developers to rewrite the application.

Relational algebra provides a mathematical basis for operations on relations. Consider `users(id, name, email)`.

| Term | Meaning in this example |
| --- | --- |
| Relation | The set of user records represented by the `users` table |
| Tuple | One row representing a user |
| Attribute | A named column such as `email` |
| Domain | The set of values allowed for an attribute |

SQL queries are **declarative**. If `users` also has a `city` column, the following query requests the names of all users in Moscow.

```sql
SELECT name
FROM users
WHERE city = 'Moscow';
```

The optimizer decides whether to scan the table or use an index and whether any intermediate step requires sorting. This lets the database adapt the plan as data changes. Queries using shared SQL syntax can also move between systems with relatively few changes.

### Five operations on orders

**Filtering** keeps rows that satisfy a condition. This query returns paid orders with all their columns.

```sql
SELECT *
FROM orders
WHERE status = 'paid';
```

**Projection** chooses the columns to return. Here every order contributes just its identifier and total.

```sql
SELECT id, total
FROM orders;
```

A **join** combines related rows. Each order with a matching user contributes that user's name and the order total.

```sql
SELECT u.name, o.total
FROM users u
JOIN orders o ON u.id = o.user_id;
```

**Aggregation** groups rows and computes summaries. The result has one row per `user_id` present in `orders`, with the number and total value of that user's orders.

```sql
SELECT user_id, COUNT(*), SUM(total)
FROM orders
GROUP BY user_id;
```

**Sorting** puts the result in a requested order. With a creation time on every row, the newest orders appear first.

```sql
SELECT *
FROM orders
ORDER BY created_at DESC;
```

## Designing tables and protecting data

An **entity–relationship (ER) diagram** describes entities, their attributes, and their relationships. In an online store a user places orders, and an order contains products. A single product can appear in many orders.

### Normalization

Normalization reduces duplication and prevents insertion, update, and deletion anomalies. For example, storing a user's address in each order could leave several conflicting addresses after an incomplete update if all copies are supposed to represent the current address.

**First normal form (1NF)** treats each attribute value as atomic for the model. If users can have several independently searchable emails, a comma-separated list makes individual addresses hard to constrain.

| id | emails |
| --- | --- |
| 1 | a@mail.com, b@mail.com |

A separate `user_emails` table can store one address per row.

| user_id | email |
| --- | --- |
| 1 | a@mail.com |
| 1 | b@mail.com |

**Second normal form (2NF)** requires 1NF and rules out partial dependencies of non-key attributes on a candidate key. For example, if an order line has the key `(order_id, product_id)`, the quantity depends on both columns. A product's current name depends on `product_id` alone and belongs in the products table.

**Third normal form (3NF)** also addresses transitive dependencies. If `order_id` determines `user_id` and `user_id` determines the user's current email, storing that email in `orders` repeats a fact about a user. Keep it with the user. Formally, for every nontrivial functional dependency, the determinant must be a superkey or the dependent attribute must belong to a candidate key.

### Constraints

The following standalone table definition shows how SQL rejects invalid changes.

```sql
CREATE TABLE users (
    id BIGINT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    age INT CHECK (age >= 0)
);
```

- `PRIMARY KEY` identifies the row and requires a unique, non-null `id`.
- `UNIQUE` rejects repeated email addresses. `NOT NULL` requires each user to supply one.
- `CHECK` rejects negative ages. An unknown age still passes because `age` is nullable.
- A `FOREIGN KEY` on `orders.user_id` could require each supplied user ID to match an existing row in `users`.

See [[SQL_Database_Keys|Database keys in SQL]] for the differences between these identifiers.

### Transactions and ACID

A **transaction** groups operations into one logical unit. A transfer between accounts should debit the sender and credit the recipient together. Four properties, abbreviated **ACID**, explain the guarantees a transactional system can provide.

| Property | What it means for a transfer |
| --- | --- |
| Atomicity | Both changes commit together or both roll back. |
| Consistency | Correct transaction logic and enforced constraints take the database from one valid state to another. |
| Isolation | The isolation level controls what concurrent transfers can see and how they can affect one another. |
| Durability | Once the transfer commits durably, its effects survive a crash. |

These properties matter in banking, accounting, and enterprise resource planning (ERP) systems.

## Why distribution changes the design

Traditional relational systems often scaled **vertically** by adding processors, increasing memory, or installing faster disks. **Horizontal scaling** spreads work across servers. A join may now move large amounts of data over the network. A transaction touching several nodes needs coordination, and global locks can delay other transactions. Keeping a single consistent view gets harder when nodes cannot communicate.

### Replication, sharding, and clusters

A **cluster** is a group of servers that work together as one system. Two common ways to distribute data solve different problems.

- **Replication** copies data between servers for redundancy, fault tolerance, and read scaling. A primary–replica arrangement has one writer. A multi-primary arrangement allows several. Synchronous replication waits for required acknowledgments, while asynchronous replicas can lag behind a successful write.
- **Sharding** splits records across servers. One shard might hold users `1–1,000,000` and another users `1,000,001–2,000,000`. A hash of the key can also select a shard. Each shard can have its own replicas.

### Network partitions and the CAP theorem

A network partition leaves groups of nodes unable to communicate. The **CAP theorem** describes a limit on what a distributed service can guarantee during such a split.

- **Consistency** means operations appear to act on a single up-to-date copy. A read that starts after a write completes must see that write or a later one.
- **Availability** means every request to a functioning node eventually gets a valid response.
- **Partition tolerance** means the system must handle the loss of communication between groups of nodes.

Suppose a user changes an email address on one side of a partition. The other side cannot confirm the latest value. It can delay or reject a read to preserve strong consistency, or serve a possibly stale address to remain available. It cannot guarantee both properties throughout the partition.

With **eventual consistency**, replicas converge once communication resumes and writes stop. Some systems offer **tunable consistency** by letting clients choose how many replicas must acknowledge a read or write. Quorum protocols use overlapping sets of replicas to coordinate reads and writes. The guarantees also depend on how the protocol handles concurrent updates.

## Why NoSQL systems emerged

Large services often need high availability, flexible records, and fast reads and writes across many nodes. A session lookup, for example, rarely needs a join. Specialized databases can optimize for that operation. The label **NoSQL**, often expanded as “Not Only SQL,” covers several models, some of which also offer SQL-like queries.

### Key-value stores

A key maps directly to a value.

```text
user:123 -> {"name":"Ivan","age":25}
```

If the application already knows `user:123`, it can fetch Ivan's profile in one lookup. Keys are easy to partition across a cluster, which makes the model useful for distributed caches, sessions, profiles, and counters.

A basic key-value interface treats the value as opaque. Finding all users aged 25, joining records, or calculating aggregates may require a separate index or another system. Redis, Riak, Dynamo-style stores, and Amazon DynamoDB support this access pattern.

### Document databases

A document database understands the fields inside a record, usually represented in a format similar to JavaScript Object Notation (JSON).

```json
{
  "id": 1,
  "name": "Ivan",
  "emails": ["a@mail.com", "b@mail.com"],
  "address": {
    "city": "Moscow",
    "street": "Lenina"
  }
}
```

An application can retrieve Ivan's addresses and emails together. A field index can support queries on `address.city`. Documents in the same collection can have different shapes, which helps when the schema changes frequently or application objects already resemble JSON.

Flexible schemas can require explicit validation. Complex relationships across documents can make a relational design easier to maintain. MongoDB, Couchbase, and CouchDB are examples of document databases.

### Wide-column or column-family stores

Wide-column systems organize data by row keys and groups of columns. In Cassandra, the **partition key** determines which nodes hold a partition, and **clustering columns** determine row order within it.

For a query that fetches all events for one user on one day, use the user and date as a partition key and order the events by time. A similar design can retrieve a customer's orders chronologically.

This approach supports high write volumes, time series, event streams, and activity histories. Design the tables around known read patterns because joins are limited and an unexpected lookup may have to touch many partitions. Cassandra, HBase, and ScyllaDB belong to this family.

### Graph databases

A property graph represents objects as **vertices** and relationships as **edges**. Both can carry properties.

```text
User A --friends with--> User B --works at--> Company C
```

A traversal can find companies where a user's friends work, friends of friends, or every connection within three steps. Graphs naturally express many-to-many relationships and path searches. Applications include social networks, recommendations, fraud detection, route planning, supply chains, and dependency analysis.

The extra modeling work may add little for simple tables or routine transaction processing. Examples include Neo4j, JanusGraph, and ArangoDB.

## Transaction processing and analytics

**Online transaction processing (OLTP)** and **online analytical processing (OLAP)** describe workloads. A single store may need both.

| Criterion | OLTP | OLAP |
| --- | --- | --- |
| Typical question | Can this customer place an order now? | How much did each region sell last year? |
| Access pattern | Many short inserts, updates, deletes, and lookups | Large scans, joins, and complex aggregates |
| Main concern | Prompt responses and consistent changes | Efficient reporting across historical data |
| Applications | Online stores, banking, customer relationship management (CRM), ERP | Dashboards, data warehouses, sales analysis, metrics monitoring |
| Common choice | Transactional relational database | Column-oriented analytical database |

### How column-oriented storage helps

A **column-oriented analytical database** stores values from the same column together. To sum sales across millions of orders, the engine can read `total` without fetching every customer name and delivery address. Similar values often compress well. This layout suits business intelligence (BI), reporting, and data marts, although frequent updates to individual rows can be expensive.

The word *column* has two meanings here. A wide-column model describes how to address and group records by key. Column-oriented storage describes how an engine physically lays out values for scanning. Examples of analytical systems that use columnar storage include ClickHouse, Vertica, Apache Druid, and BigQuery.

## Relational databases, NoSQL, and hybrid systems

| Criterion | Traditional relational systems | Specialized NoSQL systems |
| --- | --- | --- |
| Schema | Explicit constraints help enforce business rules. Changing heterogeneous records may require migrations. | Some models accommodate varied records readily. Validation may move into the application. |
| Query flexibility | SQL, joins, and mature optimizers support many combinations of related data. | Known access patterns can be fast. New queries may need a different data layout. |
| Transactions | ACID transactions can cover several related tables. | Guarantees vary by engine and by the records involved. |
| Distribution | Cross-node joins and transactions can require substantial coordination. | Many designs distribute work by key and provide high availability, sometimes with weaker consistency. |

**NewSQL** or distributed SQL systems combine SQL and transactions with horizontal scaling. Examples include CockroachDB, Google Spanner, and YugabyteDB. They retain the relational interface while coordinating distributed work internally.

Relational systems have also adopted features associated with specialized databases. Depending on the engine, these include JSON and binary JSON (`JSONB`), full-text search, extensible index types, partitioning, and extensions for distributed execution.

## Quick selection guide

| Choose this model | When the main requirement is | Examples |
| --- | --- | --- |
| Relational | Joins, strict integrity, and transactions over well-defined tables | PostgreSQL, MySQL, MariaDB, Oracle Database, Microsoft SQL Server |
| Key-value | Very fast access to simple values by a known key | Redis, Riak, DynamoDB |
| Document | Nested JSON-like objects with a changing schema | MongoDB, Couchbase, CouchDB |
| Wide-column | Large distributed writes and predictable reads by key or time | Cassandra, HBase, ScyllaDB |
| Graph | Traversals, recommendations, and path searches | Neo4j, JanusGraph, ArangoDB |
| Column-oriented analytical | Frequent scans and aggregates across large, mostly read-only datasets | ClickHouse, Vertica, Druid, BigQuery |

Start with the most important query and the updates that must succeed together. Then check how much data the system must handle, how quickly replicas must agree, and which operations must remain available during a failure.
