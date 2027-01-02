---
title: "S3 Data Lakes and S3 Tables"
aliases:
  - "S3 Tables: введение"
  - "S3 в Data Lake"
  - "RustFS Iceberg REST Catalog"
tags:
  - s3
  - rustfs
  - data-lake
  - iceberg
  - s3-tables
  - course
---

# S3 Data Lakes and S3 Tables

A **data lake** combines storage, processing and analysis for datasets from many sources. S3 holds the files, a catalog helps clients locate tables, and a query engine reads the data to calculate results.

## Follow an order through a data lake

An online store exports orders from PostgreSQL, collects user events from its backend, receives supplier spreadsheets and stores product photos. It can retain original files alongside cleaned datasets without first converting every input to a row in one database.

| Zone | Contents | Example S3 key |
| --- | --- | --- |
| Raw | Unmodified source data | `raw/orders/2026-10-29.csv` |
| Processed | Validated and transformed orders | `processed/orders/part-0001.parquet` |
| Curated | Sales totals prepared for reporting | `curated/sales/daily.parquet` |

These zones are a design convention. An application can use [[S3_Object_Keys_And_Listing|prefixes]] within one bucket or assign separate [[S3_Buckets|buckets]] to them. S3 does not create the zones automatically.

```mermaid
flowchart TD
    S["PostgreSQL, service events, CSV"] --> I["Ingestion"]
    I --> R[("S3 or RustFS · raw objects")]
    R --> P["Processing with Python or Spark"]
    P --> C[("S3 or RustFS · processed objects")]
    C --> Q["Query engine · Spark, DuckDB or Trino"]
    Q --> U["Report or application"]
```

**Ingestion** brings the inputs into storage. **Processing** cleans, joins or converts them. A **query engine** reads the selected files and evaluates operations such as `SELECT`, `JOIN` and `GROUP BY`. When a client uploads `s3://lake/raw/orders.csv`, an ordinary S3 PUT stores the bytes. The reader interprets `order_id,price` as a header.

## From 365 files to one table

Suppose an analyst needs a year of sales. Each day contributes one file. Comma-separated values (CSV) store rows as text. Apache Parquet stores columns in a binary format that supports compression and selective reads. Readers can treat the 365 related files as a dataset.

Now a supplier corrects yesterday's orders. Both the old file and its replacement might still exist. A listing alone cannot tell the analyst which files belong to the current table, which schema to use or whether a multi-file update is complete.

**Apache Iceberg** describes a table over files. Its metadata records schema and snapshots. A **catalog** resolves a table name to its current metadata. A reader can locate the selected snapshot and follow its manifests to the data files. File format, table format and catalog each answer a different question.

## How RustFS exposes the catalog

In the RustFS preview described in the source material, the S3 API and an Iceberg REST catalog share port `9000`. A client such as PyIceberg or Spark uses the catalog to resolve a table and the object API to read or write its files.

```mermaid
flowchart TB
    E["Iceberg client"] -->|Names and table metadata| K["RustFS Iceberg REST catalog"]
    E -->|Read and write files| S["RustFS S3 API"]
    K -->|Persist catalog state| S
    S --> D[("Data and metadata objects")]
```

| Term | Role | Example |
| --- | --- | --- |
| Table bucket | Existing RustFS bucket registered with the catalog | `s3-course-tables` |
| Warehouse | Root storage location for tables | `s3-course-tables` |
| Namespace | Logical group of tables | `sales` |
| Table | Named dataset with a schema and metadata | `sales.orders` |
| REST catalog | HTTP interface for catalog operations | `/iceberg/v1` |
| Query engine | Reads files and evaluates queries | Spark or DuckDB |

A table called `sales.orders` might have columns `order_id` and `amount`. A client should discover it through the catalog. Looking for a single object named `orders` is insufficient.

## Interpret the Console

The original Console example shows `s3-course-cluster26` selected with status **Not enabled**. It is an ordinary bucket that has not been registered as a warehouse. The following values describe that example. The installed build may expose different controls.

| Console field | How to read it |
| --- | --- |
| Catalog endpoint · `/iceberg/v1` | Catalog routes, separate from ordinary object operations |
| Catalog backing · Object-backed | RustFS stores the catalog state as objects in this configuration |
| Credential mode · Client-provided S3 credentials | The client supplies credentials with the necessary permissions |
| Catalog contract · 21 endpoints | Count of supported API routes in the example, independent of table count |
| Warehouse · `s3://s3-course-cluster26/` | Candidate storage root for the selected bucket |
| Enable table bucket | Register that bucket with the catalog |

Amazon S3 Tables uses a distinct table bucket resource. The RustFS preview registers an existing bucket. Do not assume full compatibility with the AWS control API.

## Try a disposable warehouse

Use a [[RustFS_Local_Deployment|local RustFS instance]] with the **S3 Tables** feature available in the [Console](http://127.0.0.1:9001). If the feature is missing, record the build and stop at the conceptual comparison.

> [!warning] Use a new, empty bucket
> Keep `s3-course-cluster26` and shared test buckets unchanged. The RustFS preview described here excludes table buckets from ordinary [[S3_Lifecycle|lifecycle expiration]]. Enabling a bucket changes its management behavior. It does not turn existing CSV or Parquet objects into Iceberg tables.

1. In **Buckets**, create `s3-course-tables` or choose another unused name.
2. Open **S3 Tables**, select the new bucket and verify **Not enabled**.
3. Choose **Enable table bucket** and check that the status changes. Registration alone should leave the user table list empty.
4. Inspect **Namespaces**, **Tables** and **Views** if available. A view stores a named query definition. It need not duplicate the underlying files.
5. If supported, create the namespace `sales`. Creating a key with prefix `sales/` in the bucket would not perform this catalog operation.
6. If the interface supports table creation, try `orders` with columns `order_id` and `amount`. Otherwise use an Iceberg client for this separate operation or stop after inspecting the warehouse.
7. Compare **Buckets** with **S3 Tables**. Locate the object keys in one and the catalog entities in the other.

Avoid deleting table metadata by hand. A catalog drop and removal of underlying files are distinct operations. The source describes an experimental feature with version-dependent maintenance and no automatic periodic maintenance by default.

## Check your understanding

If the warehouse is enabled but `sales.orders` is absent, which operation is still missing? When yesterday's file changes, which component identifies the current table state, and which component computes the new sales total?

## Sources

The original course records a documentation check on 2026-10-29.

- [AWS · S3 data lakes in lakehouse architecture](https://docs.aws.amazon.com/sagemaker-lakehouse-architecture/latest/userguide/s3-data-lakes.html)
- [AWS · Storage layer in a data analytics pipeline](https://docs.aws.amazon.com/whitepapers/latest/aws-serverless-data-analytics-pipeline/storage-layer-1.html)
- [RustFS · S3 Tables configuration and limitations](https://docs.rustfs.com/en/administration/data/s3-tables)
- [RustFS · S3 Tables support matrix](https://github.com/rustfs/rustfs/blob/main/docs/architecture/s3-tables-support-matrix.md)
- [AWS · Working with Amazon S3 Tables](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-tables.html)
