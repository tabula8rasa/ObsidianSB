---
title: "RustFS Performance Benchmarking"
aliases:
  - "RustFS PUT and GET Benchmarks"
  - "S3: урок 29"
tags:
  - s3
  - rustfs
  - capacity-planning
  - monitoring
  - performance
  - observability
  - course
---

# RustFS Performance Benchmarking

Measure PUT and GET throughput, latency and byte integrity from a Python client. Vary the object size and worker count, then match the observations to host utilization and RustFS logs.

## What the client measures

**Throughput** is completed work per second, expressed as operations/s or MiB/s. **Latency** is elapsed time for one operation. The median (p50) describes the middle request. A 95th percentile (p95) describes the slower end of the sample. More workers can increase throughput while queueing makes p95 worse.

```text
Clients --> HTTP + SigV4 --> RustFS node --> EC + metadata
                                        |           |
                                        v           v
                                    Network I/O   Disk I/O
```

CPU time goes into coding, checksums, TLS and encryption. Memory holds buffers, queues and concurrent responses. Small objects can stress metadata and input/output operations per second (IOPS). Larger transfers can expose bandwidth limits. Client traffic and peer traffic both use networking. Hot keys, version history and locks can limit concurrency.

## 1. Prepare the test

Use a healthy [[RustFS_Cluster_Deployment|four-node RustFS lab]], Python 3 with `boto3` and a dedicated `fish` terminal. The test expects a writable `s3-course-cluster26` bucket. Stop if the readiness check fails.

```fish
cd ~/s3-course/lesson-26-cluster
docker compose ps
curl -i http://127.0.0.1:9100/health/ready
```

```fish
set -gx AWS_ACCESS_KEY_ID (string replace 'RUSTFS_ACCESS_KEY=' '' \
    (grep '^RUSTFS_ACCESS_KEY=' .env))
set -gx AWS_SECRET_ACCESS_KEY (string replace 'RUSTFS_SECRET_KEY=' '' \
    (grep '^RUSTFS_SECRET_KEY=' .env))
set -gx S3_ENDPOINT http://127.0.0.1:9100
python -c 'import boto3; print(boto3.__version__)'
```

If needed, install `boto3` in an isolated [[S3_Python_boto3|Python environment]]. Record CPU, memory, Docker limits, image digest and client version.

## 2. Save `bench29.py`

The script writes random bytes into the dedicated `bench29/` prefix. **Rerunning the same profile overwrites those test keys** or adds versions. Use disposable data. The benchmark intentionally reads each bounded test object fully to compare bytes. For large application files use [[S3_Streaming|streaming]].

```python
import argparse
import math
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import boto3
from botocore.config import Config

parser = argparse.ArgumentParser()
parser.add_argument("--count", type=int, default=32)
parser.add_argument("--size-kib", type=int, default=256)
parser.add_argument("--workers", type=int, default=1)
args = parser.parse_args()
assert 1 <= args.count <= 1000
assert 1 <= args.size_kib <= 16384
assert 1 <= args.workers <= 32

bucket = "s3-course-cluster26"
endpoint = os.environ.get("S3_ENDPOINT", "http://127.0.0.1:9100")
payload = os.urandom(args.size_kib * 1024)
prefix = f"bench29/size-{args.size_kib}/workers-{args.workers}/"
keys = [f"{prefix}{i:04d}.bin" for i in range(args.count)]

client = boto3.client(
    "s3",
    endpoint_url=endpoint,
    region_name="us-east-1",
    config=Config(
        s3={"addressing_style": "path"},
        max_pool_connections=max(10, args.workers + 2),
        retries={"max_attempts": 1},
        connect_timeout=5,
        read_timeout=30,
    ),
)


def put_one(key):
    start = time.perf_counter()
    client.put_object(Bucket=bucket, Key=key, Body=payload)
    return time.perf_counter() - start


def get_one(key):
    start = time.perf_counter()
    response = client.get_object(Bucket=bucket, Key=key)
    try:
        body = response["Body"].read()
    finally:
        response["Body"].close()
    if body != payload:
        raise ValueError(f"Different bytes: {key}")
    return time.perf_counter() - start


def run_phase(name, action):
    latencies = []
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(action, key): key for key in keys}
        for future in as_completed(futures):
            latencies.append(future.result())
    elapsed = time.perf_counter() - started
    ordered = sorted(latencies)
    p95 = ordered[math.ceil(len(ordered) * 0.95) - 1]
    transferred_mib = len(keys) * len(payload) / (1024 * 1024)
    print(
        f"{name:3s} | requests={len(keys)} | "
        f"elapsed={elapsed:.3f}s | "
        f"rate={transferred_mib / elapsed:.2f} MiB/s | "
        f"ops={len(keys) / elapsed:.2f}/s | "
        f"p50={statistics.median(ordered) * 1000:.1f} ms | "
        f"p95={p95 * 1000:.1f} ms"
    )


run_phase("PUT", put_one)
run_phase("GET", get_one)
```

## 3. Run four separate profiles

```fish
# Small objects emphasize IOPS and request overhead
python bench29.py --count 64 --size-kib 16 --workers 1
python bench29.py --count 64 --size-kib 16 --workers 4

# Larger objects emphasize transfer and disk bandwidth
python bench29.py --count 24 --size-kib 1024 --workers 1
python bench29.py --count 24 --size-kib 1024 --workers 4
```

Each phase reports elapsed time, MiB/s, operations/s, median latency and nearest-rank p95. GET includes body consumption and comparison. These are end-to-end measurements including Python, HTTP, retries and Docker. A GET immediately after a PUT may hit memory caches.

Repeat each profile several times without other heavy jobs. Hold object size and count fixed while changing workers. With 24 samples, just a few slow responses heavily influence p95. Compare repeated runs before drawing conclusions.

## 4. Correlate client and host observations

In another terminal from the project directory, sample the same time window.

```fish
docker compose ps
docker stats --no-stream
docker compose logs --tail=50 node1 node2 node3 node4

df -h
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
```

Optional host tools provide more detail.

```fish
# iostat comes with sysstat
iostat -xz 1 3
# Inspect active processes
htop
```

| Observation | Investigate |
| --- | --- |
| High CPU | Coding, checksums, encryption and concurrency |
| Disk latency | `iostat` wait and utilization, shard writes and shared workloads |
| Higher latency with four workers | Queues, connection limits, locks and saturation |
| PUT and GET differ | Caches, payload sizes, transfer path and client configuration |
| S3 errors | Server logs, [[RustFS_Consistency_And_Quorum\|quorum]], timeouts and memory pressure |

The local Docker network cannot reproduce physical rack links. Check several signals before attributing a bottleneck to a single component.

## 5. Check health and telemetry

```fish
curl -i http://127.0.0.1:9100/health
curl -i http://127.0.0.1:9100/health/ready
```

The first endpoint tests liveness and the second tests readiness. The RustFS configuration described in the course exports telemetry over the **OpenTelemetry Protocol (OTLP)**. It uses a Collector to expose metrics to Prometheus rather than relying on a native `/metrics` endpoint.

```mermaid
flowchart LR
    R[RustFS] -->|OTLP| O[OpenTelemetry Collector]
    O --> P[Prometheus]
    O --> L[Loki / Tempo]
    P --> G[Grafana]
```

A separately configured Collector on the Docker network could receive HTTP telemetry at `RUSTFS_OBS_ENDPOINT=http://otel-collector:4318`. Verify available metrics against your version.

- `rustfs_runtime_readiness_ready` tracks readiness.
- `rustfs_start_total` counts process starts.
- `rustfs_heal_task_running` and `rustfs_heal_queue_delay_seconds` describe active repairs and queueing.
- `rustfs_capacity_current_bytes` reports storage use. Measure physical free disk space separately when [[RustFS_Capacity_And_Scaling|planning capacity]].

## Exercises

1. Record the four metrics for each operation in each profile. Which object size benefited more from four workers?
2. Explain a run where p95 doubles while throughput rises. Check the host and logs for evidence of queueing.
3. Identify whether warm caches could account for a fast GET. Propose a repeatable control.
4. Verify matching bytes and note any failed requests before comparing rates. Close the dedicated shell to discard temporary credentials.

## Sources

1. [RustFS — Cluster Lifecycle Operations](https://docs.rustfs.com/en/operations/cluster-lifecycle)
2. [RustFS — Pool Expansion](https://docs.rustfs.com/en/operations/scaling/storage-pool-expansion)
3. [RustFS — Rebalancing](https://docs.rustfs.com/en/operations/scaling/data-rebalancing)
4. [RustFS — Observability / OTLP](https://docs.rustfs.com/en/operations/observability)
5. [RustFS — Status Check](https://docs.rustfs.com/en/operations/status-check)
6. [RustFS — Node Healing](https://docs.rustfs.com/en/operations/high-availability/node-healing)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
