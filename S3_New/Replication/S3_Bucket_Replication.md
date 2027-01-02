---
title: "S3 Bucket Replication"
aliases:
  - "RustFS Bucket Replication"
  - "S3: урок 27"
tags:
  - s3
  - rustfs
  - replication
  - bucket-replication
  - docker-compose
  - course
---

# S3 Bucket Replication

**Bucket replication** copies selected versions from a source bucket to a destination bucket. In the asynchronous RustFS setup below, a successful source PUT can precede delivery. Upload two versions of `lab/demo.txt` and prove that the destination can serve the latest one while the source is offline.

## What survives a failure?

| Mechanism | Unit of redundancy | Check |
| --- | --- | --- |
| Full copies | Complete objects | Read one copy independently |
| Erasure coding | Shards within one set | Reconstruct from enough healthy shards |
| Bucket replication | Selected object versions | Observe new versions at the destination |
| Site replication | Objects and supported bucket and identity settings | Compare deployments |

The [[RustFS_Cluster_Architecture|four-node cluster]] simulates shards in a shared storage system. Here two single-node, single-drive (SNSD) deployments have separate processes, volumes and buckets. Both share one host disk, so neither experiment protects against failure of that disk.

```mermaid
flowchart TB
    C[S3 client] -->|PUT :9200| A[RustFS source — SNSD]
    A --> VA[(Volume source_data)]
    A -->|Asynchronous bucket replication| B[RustFS target — SNSD]
    B --> VB[(Volume target_data)]
    C -->|GET :9300| B
    VA --- SSD[One physical host SSD]
    VB --- SSD
```

## 1. Launch two independent servers

Use Linux, Docker Compose v2, AWS CLI, OpenSSL, `curl` and a new `fish` shell. Reserve ports `9200–9201` and `9300–9301`. Stop any [[RustFS_Site_Replication|two-site lab]] using the same ports.

Start with a fresh directory. Reuse its private `.env` on subsequent runs and keep it outside Git.

```fish
mkdir -p ~/s3-course/lesson-27-replication
cd ~/s3-course/lesson-27-replication

printf 'RUSTFS_ACCESS_KEY=lab%s\nRUSTFS_SECRET_KEY=%s\n' \
    (openssl rand -hex 8) \
    (openssl rand -hex 24) > .env
chmod 600 .env
```

Save the following as `compose.yaml`.

```yaml
x-rustfs: &rustfs
  image: rustfs/rustfs:latest
  restart: unless-stopped
  environment:
    RUSTFS_ACCESS_KEY: ${RUSTFS_ACCESS_KEY:?set in .env}
    RUSTFS_SECRET_KEY: ${RUSTFS_SECRET_KEY:?set in .env}
    RUSTFS_VOLUMES: /data
    RUSTFS_ADDRESS: ":9000"
    RUSTFS_CONSOLE_ADDRESS: ":9001"
    RUSTFS_CONSOLE_ENABLE: "true"
    RUSTFS_OBS_LOGGER_LEVEL: "info"

services:
  source:
    <<: *rustfs
    ports:
      - "127.0.0.1:9200:9000"
      - "127.0.0.1:9201:9001"
    volumes:
      - source_data:/data

  target:
    <<: *rustfs
    ports:
      - "127.0.0.1:9300:9000"
      - "127.0.0.1:9301:9001"
    volumes:
      - target_data:/data

volumes:
  source_data:
  target_data:
```

```fish
docker compose config -q
docker compose up -d
docker compose ps

curl -i http://127.0.0.1:9200/health/ready
curl -i http://127.0.0.1:9300/health/ready
```

Wait until both readiness checks succeed. In a fresh terminal without other AWS session credentials, load the local keys and region.

```fish
set -gx AWS_ACCESS_KEY_ID (string replace 'RUSTFS_ACCESS_KEY=' '' \
    (grep '^RUSTFS_ACCESS_KEY=' .env))
set -gx AWS_SECRET_ACCESS_KEY (string replace 'RUSTFS_SECRET_KEY=' '' \
    (grep '^RUSTFS_SECRET_KEY=' .env))
```

```fish
set -gx AWS_DEFAULT_REGION us-east-1
```

## 2. Enable versioning on both buckets

```fish
aws --endpoint-url http://127.0.0.1:9200 --region us-east-1 \
    s3api create-bucket --bucket s3-course-repl27-src
aws --endpoint-url http://127.0.0.1:9300 --region us-east-1 \
    s3api create-bucket --bucket s3-course-repl27-dst

aws --endpoint-url http://127.0.0.1:9200 \
    s3api put-bucket-versioning --bucket s3-course-repl27-src \
    --versioning-configuration Status=Enabled
aws --endpoint-url http://127.0.0.1:9300 \
    s3api put-bucket-versioning --bucket s3-course-repl27-dst \
    --versioning-configuration Status=Enabled
```

Each transfer identifies a particular [[S3_Versioning|object version]]. Inspect version records on both sides before assuming that their identifiers match. Replicating delete markers and permanently removing individual versions are separate policy choices.

## 3. Configure the source rule

RustFS offers the Console and the `rc` administrative client. For this experiment use the Console.

1. Sign in at <http://127.0.0.1:9201>. Open `s3-course-repl27-src` → **Settings** → **Bucket Replication**.
2. Use `target:9000` as the endpoint, without a scheme. Disable TLS only for this isolated local network. Select `s3-course-repl27-dst`.
3. Supply the target credentials from `.env`. Set the region to `us-east-1` and choose **Asynchronous**.
4. Enable new object replication. Optionally enable **Replicate Delete Markers** for the deletion experiment. Save the rule and inspect its status.

Inside `source`, `127.0.0.1` refers to the source container itself. Docker resolves `target` internally. The mapped address `127.0.0.1:9300` belongs in **host** commands. If the rule fails, inspect `docker compose logs source` and verify the Console options for this build.

> [!warning] Disposable credentials
> These deployments share administrative keys for convenience. For real data, use a separate service identity restricted to the destination operations, protect the rule and use TLS.

## 4. Observe asynchronous delivery

```fish
printf 'replication lesson 27 v1\n' > repl27.txt
aws --endpoint-url http://127.0.0.1:9200 \
    s3api put-object --bucket s3-course-repl27-src \
    --key lab/demo.txt --body repl27.txt
```

Allow time for delivery. If HEAD fails, check the rule status and retry before downloading.

```fish
aws --endpoint-url http://127.0.0.1:9300 \
    s3api head-object --bucket s3-course-repl27-dst --key lab/demo.txt
aws --endpoint-url http://127.0.0.1:9300 \
    s3api get-object --bucket s3-course-repl27-dst \
    --key lab/demo.txt received27.txt
cmp repl27.txt received27.txt
```

A silent `cmp` confirms identical content. Write a second version and compare both histories.

```fish
printf 'replication lesson 27 v2\n' > repl27.txt
aws --endpoint-url http://127.0.0.1:9200 \
    s3api put-object --bucket s3-course-repl27-src \
    --key lab/demo.txt --body repl27.txt

aws --endpoint-url http://127.0.0.1:9200 \
    s3api list-object-versions --bucket s3-course-repl27-src --prefix lab/demo.txt
aws --endpoint-url http://127.0.0.1:9300 \
    s3api list-object-versions --bucket s3-course-repl27-dst --prefix lab/demo.txt
```

On a fresh run, wait until both lists contain the two versions for the key. Check the latest destination bytes before the failure test.

## 5. Read while the source is offline

The next commands interrupt the source service. Use the isolated lab only and restart the source even if the comparison fails.

```fish
docker compose stop source
aws --endpoint-url http://127.0.0.1:9300 \
    s3api get-object --bucket s3-course-repl27-dst \
    --key lab/demo.txt after-source-stop27.txt
cmp repl27.txt after-source-stop27.txt
docker compose start source
```

A matching file demonstrates independent reads of delivered data. Clients still need an explicit destination endpoint or failover mechanism. The experiment supplies no timing guarantee or protection against loss of the shared physical disk.

## Exercises and cleanup

1. In the disposable source bucket, after enabling marker replication, delete the test key without specifying a version. Compare `list-object-versions` on both sides. Identify the marker and the surviving versions.
2. Stop `target`, upload another version, restart `target` and measure how long delivery takes. Monitor failures as well as successful transfers.
3. Explain which shared components would fail if the host lost power.
4. Choose between an independent backup, bucket replication, [[RustFS_Site_Replication|site replication]] and [[RustFS_Erasure_Coding|erasure coding]] for recovery from accidental deletion, object distribution, synchronizing sites and local disk failure. Consider whether the deletion itself propagates.

Use `docker compose down` to retain named volumes. **Adding `-v` deletes the lab volumes.** Close the dedicated shell to discard the exported credentials.

## Sources

1. [RustFS — Bucket Replication](https://docs.rustfs.com/en/administration/data/bucket/replication)
2. [RustFS — Site Replication](https://docs.rustfs.com/en/operations/high-availability/site-replication)
3. [RustFS — SNSD, SNMD, MNMD](https://docs.rustfs.com/en/installation/linux)
4. [AWS S3 — Replication](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication.html)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
