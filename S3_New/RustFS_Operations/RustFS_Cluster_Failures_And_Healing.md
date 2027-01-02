---
title: "RustFS Cluster Failures and Healing"
aliases:
  - "RustFS Node Recovery"
  - "S3: урок 28"
tags:
  - s3
  - rustfs
  - consistency
  - quorum
  - healing
  - fault-tolerance
  - course
---

# RustFS Cluster Failures and Healing

Measure what remains readable and writable when one or two of four RustFS nodes stop. Restore the nodes, compare the original bytes and distinguish a process restart from **healing**, which reconstructs missing or inconsistent shards.

> [!warning] Controlled outage
> Use only an isolated [[RustFS_Cluster_Deployment|four-node Docker lab]] with one drive per node, a 2+2 layout, ports `9100` and `9102` and an existing disposable bucket `s3-course-cluster26`. These commands interrupt services and overwrite test keys. Keep all named volumes.

## 1. Establish a healthy baseline

Use a dedicated `fish` shell with AWS CLI, Docker Compose and `curl`. If containers were removed, run `docker compose up -d` from the project directory first.

```fish
cd ~/s3-course/lesson-26-cluster
docker compose ps
docker compose start node1 node2 node3 node4

curl -i http://127.0.0.1:9100/health/ready
curl -i http://127.0.0.1:9102/health/ready
```

Export the cluster credentials in this shell.

```fish
set -gx AWS_ACCESS_KEY_ID (string replace 'RUSTFS_ACCESS_KEY=' '' \
    (grep '^RUSTFS_ACCESS_KEY=' .env))
set -gx AWS_SECRET_ACCESS_KEY (string replace 'RUSTFS_SECRET_KEY=' '' \
    (grep '^RUSTFS_SECRET_KEY=' .env))
```

```fish
set -gx AWS_DEFAULT_REGION us-east-1
```

Write through node 1, read through node 2 and compare.

```fish
printf 'lesson 28: quorum and recovery\n' > lesson28.txt
aws --endpoint-url http://127.0.0.1:9100 --region us-east-1 \
    s3api put-object --bucket s3-course-cluster26 \
    --key lesson28/control.txt --body lesson28.txt

aws --endpoint-url http://127.0.0.1:9102 --region us-east-1 \
    s3api get-object --bucket s3-course-cluster26 \
    --key lesson28/control.txt before28.txt
cmp lesson28.txt before28.txt
```

**Stop here** if either readiness probe fails or `cmp` reports differences. Repair the baseline before inducing a fault.

## 2. Lose one node

Stop node 4 while keeping both client entry points online.

```fish
docker compose stop node4
curl -i http://127.0.0.1:9100/health
curl -i http://127.0.0.1:9100/health/ready

aws --endpoint-url http://127.0.0.1:9100 \
    s3api get-object --bucket s3-course-cluster26 \
    --key lesson28/control.txt one-node-down28.txt
cmp lesson28.txt one-node-down28.txt

printf 'created with node4 stopped\n' > write28.txt
aws --endpoint-url http://127.0.0.1:9100 \
    s3api put-object --bucket s3-course-cluster26 \
    --key lesson28/write-during-failure.txt --body write28.txt
```

Three shards satisfy the basic [[RustFS_Consistency_And_Quorum|read and write thresholds]]. Record the HTTP responses, AWS CLI exit status (`echo $status` immediately after each call in fish) and RustFS logs. Compare process liveness with storage readiness.

Restore the node even if a request failed.

```fish
docker compose start node4
docker compose logs --tail=50 node4
curl -i http://127.0.0.1:9100/health/ready
```

## 3. Lose two nodes

Wait until all four nodes are ready and any outstanding repairs finish. Leave node 1 available as the client endpoint.

```fish
docker compose ps
docker compose stop node3 node4

curl -i http://127.0.0.1:9100/health/ready

aws --endpoint-url http://127.0.0.1:9100 \
    --cli-connect-timeout 3 --cli-read-timeout 5 \
    s3api get-object --bucket s3-course-cluster26 \
    --key lesson28/control.txt two-nodes-down28.txt

printf 'should require write quorum\n' > write-fail28.txt
aws --endpoint-url http://127.0.0.1:9100 \
    --cli-connect-timeout 3 --cli-read-timeout 5 \
    s3api put-object --bucket s3-course-cluster26 \
    --key lesson28/attempt-two-down.txt --body write-fail28.txt
```

The two remaining shards may suffice for reconstruction. GET still depends on metadata and locks. A failed read does not establish permanent loss. Three write acknowledgments are impossible. Treat a timeout as an unknown outcome and check the key after recovery before deciding whether to retry.

**Restart both nodes immediately** regardless of the previous command's outcome. Wait for readiness, then compare the recovered file.

```fish
docker compose start node3 node4
docker compose ps
curl -i http://127.0.0.1:9100/health/ready

aws --endpoint-url http://127.0.0.1:9100 \
    s3api get-object --bucket s3-course-cluster26 \
    --key lesson28/control.txt recovered28.txt
cmp lesson28.txt recovered28.txt
```

If readiness is still pending, retry the final read after the cluster settles. Check `lesson28/write-during-failure.txt` separately if its PUT succeeded. Compare its downloaded contents with `write28.txt`.

## 4. Determine whether healing was needed

Restarting an unchanged volume can bring existing shards back without any reconstruction. A write while a node was offline can leave it missing a shard. Replacing a failed drive with empty storage can require a much larger repair. RustFS can initiate repair through `autoHeal`, the scanner, `readRepair` or administrative operations.

With the RustFS administrative client `rc` installed and an alias named `cluster26` configured for this lab, inspect status and preview a bucket repair.

```text
rc ready cluster26
rc admin info storage cluster26
rc admin scanner status cluster26
rc admin heal status cluster26

# Preview the plan for this bucket only
rc admin heal start cluster26 --bucket s3-course-cluster26 --dry-run
```

The alias identifies a deployment. Leave `.rustfs.sys`, `format.json`, `xl.meta` and shards untouched. A disk replacement or manual deep heal requires a separate plan, verified topology and backups. Healing cannot reconstruct beyond the coding limit, undo a deliberate deletion or restore a failed host from its own lost disk.

## Final checks

- [ ] Record GET, PUT, readiness and logs for each outage.
- [ ] Verify that all four containers are running and the control file still matches.
- [ ] Distinguish an unreachable entry point, a quorum failure and irreversible loss.
- [ ] Outline a real replacement procedure covering detection, drive identity and path, replacement, healing and a verified read.

Close the dedicated shell to discard temporary credentials.

## Sources

1. [RustFS — Cluster Lifecycle Operations: layout, quorum, healing](https://docs.rustfs.com/en/operations/cluster-lifecycle)
2. [RustFS — Node Healing](https://docs.rustfs.com/en/operations/high-availability/node-healing)
3. [RustFS — Status Check](https://docs.rustfs.com/en/operations/status-check)
4. [RustFS — Erasure Coding](https://github.com/rustfs/rustfs/blob/main/docs/architecture/erasure-coding.md)
5. [AWS S3 — Consistency model](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
