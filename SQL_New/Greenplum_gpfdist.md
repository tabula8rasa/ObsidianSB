---
title: "Parallel File Loading with gpfdist in Greenplum"
aliases:
  - "Greenplum Parallel File Server"
tags:
  - greenplum
  - gpfdist
  - etl
  - external-tables
---

# Parallel File Loading with gpfdist in Greenplum

**gpfdist** is a standalone Greenplum file server that streams records over HTTP to several primary segments at once. For example, multiple segments can read one `sales.csv` file together and insert its rows into a distributed table.

Explore the [[gpfdist_interactive_demo.html|interactive gpfdist demonstration]].

## How a scan shares one file

1. The coordinator accepts `INSERT INTO target SELECT * FROM ext_source`, plans it and starts the distributed scan. The incoming rows bypass the coordinator.
2. Each participating primary segment opens an HTTP connection to `gpfdist` and sends a `GET` request.
3. The server groups connections for the same scan into a session using `X-GP-XID`, `X-GP-CID` and `X-GP-SN`.
4. The server reads files sequentially from its `-d` directory, builds blocks of complete records and distributes them among the connections. One request streams successive blocks until reading finishes.
5. Each primary parses its share of the CSV or text records and passes rows to the next plan operator. No segment needs a complete copy of the file.
6. Greenplum uses the destination table's `DISTRIBUTED BY` key to determine where to insert each row. The plan may include `Redistribute Motion` to move rows between segments. Mirrors receive changes through replication from their primaries.

```mermaid
flowchart TD
  F[CSV files on the ETL host] --> S[gpfdist on port 8081]
  S -->|Parallel HTTP streams of record blocks| P[External Scan on primary segments]
  P --> M{Redistribution required?}
  M -->|Yes| R[Redistribute Motion by target key]
  M -->|No| I[Insert on target primaries]
  R --> I
  I --> W[Replicate to mirrors]
```

> [!important] Reading and storage are separate decisions
> A block can reach a different segment on the next scan. Its assignment is independent of `segment_id` and the destination key. The number of streams depends on the participating primaries, Greenplum settings, server configuration and input files.

## Load a CSV file

Start the server on the machine holding the files, often a dedicated extract, transform and load (ETL) host. Every participating segment host needs access to port `8081`. Use a compatible Greenplum major version.

```bash
# On the ETL host, /srv/etl/sales.csv contains a header and data rows.
gpfdist -d /srv/etl -p 8081 -l /tmp/gpfdist.log &
gpfdist --version
ps -ef | grep '[g]pfdist'
ss -lnt | grep ':8081'
```

Create a readable external table that references the file. With `HEADER`, every file matched by a pattern must have a header row. Creating the definition copies no data.

```sql
CREATE EXTERNAL TABLE ext_sales (
    id BIGINT,
    customer_id BIGINT,
    amount NUMERIC(12,2)
)
LOCATION ('gpfdist://etl-host:8081/sales.csv')
FORMAT 'CSV' (HEADER);

CREATE TABLE sales (
    id BIGINT,
    customer_id BIGINT,
    amount NUMERIC(12,2)
) DISTRIBUTED BY (customer_id);

EXPLAIN INSERT INTO sales SELECT * FROM ext_sales;
INSERT INTO sales SELECT * FROM ext_sales;
ANALYZE sales;

-- Count rows stored on each segment
SELECT gp_segment_id, COUNT(*) FROM sales GROUP BY 1 ORDER BY 1;
```

Check `EXPLAIN` for `Redistribute Motion`. The final query counts rows where Greenplum stored them, which can differ from the number each segment read. Dropping the definition with `DROP EXTERNAL TABLE ext_sales;` leaves the CSV intact.

## Export rows to a file

```sql
CREATE WRITABLE EXTERNAL TABLE export_sales (
    id BIGINT,
    customer_id BIGINT,
    amount NUMERIC(12,2)
)
LOCATION ('gpfdist://etl-host:8081/export_sales.csv')
FORMAT 'CSV';

INSERT INTO export_sales SELECT * FROM sales;
```

The primaries send rows to the server, which writes the file on the gpfdist host. The location configuration and implementation determine the output layout and file count.

## Operate the server

Use these commands as a reference. If the example server is running, skip the start command. Replace `<PID>` with the process ID of your own server before stopping it.

```bash
gpfdist --help              # Options
gpfdist --version           # Utility version
gpfdist -d /srv/etl -p 8081 -l /tmp/gpfdist.log &
ps -ef | grep '[g]pfdist'  # Find the process ID
kill <PID>                 # Stop your own process gracefully
```

- Plain `gpfdist://` traffic is unencrypted. For Transport Layer Security (TLS), configure certificates with `gpfdist --ssl` and use `gpfdists://`.
- When throughput falls, check network capacity, ETL disk speed, CPU usage, concurrent connections and Greenplum's processing rate.

## Choose between gpfdist and PXF

| Criterion | gpfdist | [[Greenplum_PXF\|Platform Extension Framework (PXF)]] |
| --- | --- | --- |
| Sources | Files served from a directory | S3, HDFS, Hive, JDBC and others |
| Process | File server | Java service and Greenplum extension |
| Unit of parallel work | Block of records | Source fragment |
| Target distribution key | Applied by the Greenplum plan | Applied by the Greenplum plan |

## Sources

- [Greenplum 6 gpfdist utility](https://docs-cn.greenplum.org/v6/utility_guide/admin_utilities/gpfdist.html)
- [Greenplum 6 CREATE EXTERNAL TABLE](https://docs-cn.greenplum.org/v6/ref_guide/sql_commands/CREATE_EXTERNAL_TABLE.html)
- [Using gpfdist in Greengage](https://greengagedb.org/en/docs-gg/6.30.1/use_gpfdist.html)
