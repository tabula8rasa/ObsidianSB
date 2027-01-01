---
title: "Parallel External Scans with PXF in Greenplum"
aliases:
  - "Platform Extension Framework"
tags:
  - greenplum
  - pxf
  - etl
  - mpp
---

# Parallel External Scans with PXF in Greenplum

The **Platform Extension Framework (PXF)** lets Greenplum primary segments read external sources in parallel through Java services. When loading orders from S3, a segment can read one fragment of a file while a different segment stores the resulting rows.

Try the [[pxf_ingestion_visual_lab.html|interactive PXF ingestion lab]].

## Architecture

![[Pasted image 20261014144450.png|800]]

- The **coordinator** accepts SQL, builds the plan and distributes it.
- Each participating **primary segment** runs an `External Scan`, requests fragments, receives rows and participates in the insert.
- The **PXF extension** is native Greenplum code that communicates with PXF over HTTP using a REST interface.
- A **PXF server** usually runs in one Java virtual machine (JVM) per segment host. Several primaries and queries share that process.
- A **mirror segment** receives the changes through Greenplum replication from its primary. It has no direct role in the PXF scan.

| Component | Responsibility |
| --- | --- |
| Profile | Selects the Fragmenter, Accessor and Resolver implementations for a source and format, such as `s3:csv`, `hdfs:parquet` or `jdbc`. |
| Fragmenter | Uses metadata to list logical fragments such as files, byte ranges, Hadoop Distributed File System (HDFS) splits or Java Database Connectivity (JDBC) partitions. It leaves row retrieval to the Accessor. |
| Accessor | Reads records from an assigned fragment through the source API. |
| Resolver | Converts external records to Greenplum fields and performs the reverse conversion on writes. |

`PROFILE` determines how PXF handles data. `SERVER` selects a named connection configuration, independent of the Java process serving the request. Supported sources include S3, MinIO, HDFS, Hive and JDBC databases.

## Follow an insert from source to storage

1. The client runs `INSERT INTO target SELECT ... FROM ext_source`. The coordinator distributes the plan.
2. During the external scan, each participating primary sends a **fragmentation call** to its local PXF server.
3. PXF checks its local fragment cache. On a miss, the first thread calls the Fragmenter to read source metadata. Other threads with the same key can reuse the list.
4. Each primary receives the ordered list and independently selects its own fragments using a deterministic modulo calculation.
5. For each assigned fragment, the primary makes a **bridge call**. The Accessor reads records and the Resolver converts them.
6. PXF streams rows back without buffering the entire dataset in memory. The plan may use `Redistribute Motion` to route rows according to the destination table's `DISTRIBUTED BY` key.
7. The destination primary inserts the rows. Greenplum replicates its changes to the mirror.

```mermaid
flowchart TD
    A[Client submits INSERT SELECT] --> B[Coordinator distributes the plan]
    B --> C[Primary runs External Scan]
    C --> D[Fragmentation call to local PXF]
    D --> E{Cached fragments?}
    E -->|No| F[Fragmenter reads metadata]
    E -->|Yes| G[Ordered fragment list]
    F --> G
    G --> H[Primary selects fragments by modulo]
    H --> I[Bridge calls to Accessor and Resolver]
    I --> J[Stream rows to the primary]
    J --> K{Motion required?}
    K -->|Yes| L[Redistribute by target key]
    K -->|No| M[Insert on destination primary]
    L --> M
    M --> N[Replicate to mirror]
```

> [!important] Two independent assignments
> Fragment assignment determines who reads the data. The target key determines where each row belongs. Check the plan to see whether the insert requires redistribution.

## Count calls and cache hits

Fragmentation happens when the external scan executes, before the corresponding fragments are read. Creating the external table only defines access.

In the implementation described in the PXF paper, each JVM has its own cache. Its key includes the server configuration, Greenplum transaction ID, resource path and query predicates. The documented default time to live is `10s`, configurable via `pxf.fragmenter-cache.expiration`. Expiration can trigger another metadata lookup.

Consider a coordinator and two physical segment hosts. Each host has two primaries and two mirrors for the other host's primaries. A scan involving all four primaries generates **four fragmentation calls**. With a cold cache, matching keys and successful reuse, the Fragmenter runs **twice**, once in each JVM. Additional misses increase this count. Mirrors make no calls.

## Assign fragments to segments

One published implementation of `FilterFragmentsForSegment()` in `pxf_fragment.c` uses the following rule.

$$
S = (I + (gp\_session\_id \bmod N) + gp\_command\_count) \bmod N
$$

Here $I$ is the zero-based position in the ordered list, $N$ is the number of participating segments and $S$ identifies the receiving segment. Session and command offsets vary assignments between queries to spread small lists more evenly.

For `N=4`, `gp_session_id=13` and `gp_command_count=2`, the offset is `13 % 4 + 2 = 3`.

| Primary | Assigned fragments from F0 through F7 |
| ---: | --- |
| 0 | F1, F5 |
| 1 | F2, F6 |
| 2 | F3, F7 |
| 3 | F0, F4 |

All primaries must see the same order for their independent selections to agree. Assignment policies vary by PXF version and connector. JDBC has additional configuration options.

## Load CSV orders from S3

Install PXF and configure `s3_prod` in `$PXF_BASE/servers/s3_prod/` first. Profile parameters depend on the PXF version.

```sql
-- After installing PXF and configuring S3 access
CREATE EXTENSION IF NOT EXISTS pxf;

CREATE EXTERNAL TABLE ext_orders (
    order_id BIGINT,
    customer_id BIGINT,
    amount NUMERIC(12,2)
)
LOCATION (
    'pxf://bucket/orders/?PROFILE=s3:csv&SERVER=s3_prod&SKIP_HEADER_COUNT=1'
)
FORMAT 'CSV';

CREATE TABLE orders (
    order_id BIGINT,
    customer_id BIGINT,
    amount NUMERIC(12,2)
) DISTRIBUTED BY (customer_id);

EXPLAIN (COSTS OFF)
INSERT INTO orders SELECT * FROM ext_orders;

INSERT INTO orders SELECT * FROM ext_orders;
ANALYZE orders;

SELECT gp_segment_id, COUNT(*)
FROM orders
GROUP BY gp_segment_id
ORDER BY gp_segment_id;
```

Inspect the plan for motion and compare the final row counts by segment. `DROP EXTERNAL TABLE ext_orders` removes only the external table definition. The S3 files remain in place.

## Diagnose a scan

Check the installed version and service status. Run synchronization and restart commands only when applying configuration changes. A cluster restart interrupts service.

```bash
pxf version
pxf status             # Local server
pxf cluster status     # All hosts
pxf cluster sync       # Distribute configuration
pxf cluster restart    # Restart after changes
# pxf cluster start / stop
```

```sql
SELECT extname, extversion
FROM pg_extension
WHERE extname = 'pxf';

EXPLAIN (COSTS OFF)
INSERT INTO orders SELECT * FROM ext_orders;
```

- Check `$PXF_BASE/conf/pxf-application.properties` and `$PXF_BASE/conf/pxf-env.sh` for service settings. Named connections live under `$PXF_BASE/servers/<name>/`.
- PXF consumes CPU, memory and network capacity on segment hosts. `pxf.max.threads` limits Tomcat worker threads. The cited documentation gives a default of 200. Several segments share this pool.
- Look for enough similarly sized fragments to keep readers busy. Source throughput, network bandwidth, JVM resources and motion costs all affect performance. There is no universal optimum fragment count.

For files served directly from an ETL host, see [[Greenplum_gpfdist|parallel file loading with gpfdist]].

## Sources

- [[Federated-Queries_Session.pdf|Federated queries presentation]] and [VMware's introduction to federated queries with PXF](https://blogs.vmware.com/tanzu/greenplum-pxf-for-federated-queries-gets-data-quickly-from-diverse-sources/)
- [[PXF-paper.pdf|Local PXF paper]] and [PXF Enabling Parallel Query Processing](https://blogs.vmware.com/tanzu/wp-content/uploads/sites/154/2025/04/pxf-paper.pdf), sections 4.1, 4.2–4.4 and 5.6 on fragmentation, components and caching
- [Greengage PXF configuration files](https://greengagedb.org/en/docs-pxf/current/pxf_configuration_files.html) for expiration and thread limits
- [Greengage S3 CSV example](https://greengagedb.org/ru/docs-gg/current/example_s3_text.html) for `PROFILE=s3:csv` and `SKIP_HEADER_COUNT`
