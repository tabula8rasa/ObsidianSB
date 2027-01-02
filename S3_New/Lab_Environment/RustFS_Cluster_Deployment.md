---
title: "RustFS Cluster Deployment"
aliases:
  - "Four-Node RustFS Lab"
  - "S3: урок 26"
tags:
  - s3
  - rustfs
  - cluster
  - docker-compose
  - erasure-coding
  - course
---

# RustFS Cluster Deployment

Deploy four RustFS nodes in an isolated Docker Compose project. Write `lab/test.txt` through one endpoint, read it through another and compare the bytes.

Use Linux, Docker Compose v2, OpenSSL, AWS CLI, `curl` and a fresh `fish` terminal. Reserve ports `9100`, `9101` and `9102`. Stop any other lab using them first.

> [!warning] Local simulation only
> All four volumes may occupy one physical disk. `RUSTFS_UNSAFE_BYPASS_DISK_CHECK=true` bypasses device independence checks for this simulation. Never use this shortcut on a production deployment.

## 1. Prepare an isolated project

Use a new directory. On subsequent runs keep the existing `.env` and volumes together. Keep secrets outside Git.

```fish
mkdir -p ~/s3-course/lesson-26-cluster
cd ~/s3-course/lesson-26-cluster

printf 'RUSTFS_ACCESS_KEY=lab%s\nRUSTFS_SECRET_KEY=%s\n' \
    (openssl rand -hex 8) \
    (openssl rand -hex 24) > .env
chmod 600 .env
```

## 2. Save the topology as `compose.yaml`

```yaml
x-node-common: &node-common
  image: rustfs/rustfs:latest
  restart: unless-stopped
  environment:
    RUSTFS_VOLUMES: "http://node{1...4}:9000/data"
    RUSTFS_ADDRESS: ":9000"
    RUSTFS_CONSOLE_ADDRESS: ":9001"
    RUSTFS_CONSOLE_ENABLE: "true"
    RUSTFS_ACCESS_KEY: ${RUSTFS_ACCESS_KEY:?set in .env}
    RUSTFS_SECRET_KEY: ${RUSTFS_SECRET_KEY:?set in .env}
    RUSTFS_OBS_LOGGER_LEVEL: "info"
    RUSTFS_UNSAFE_BYPASS_DISK_CHECK: "true"

services:
  node1:
    <<: *node-common
    hostname: node1
    ports:
      - "127.0.0.1:9100:9000"
      - "127.0.0.1:9101:9001"
    volumes:
      - node1_data:/data

  node2:
    <<: *node-common
    hostname: node2
    ports:
      - "127.0.0.1:9102:9000"
    volumes:
      - node2_data:/data

  node3:
    <<: *node-common
    hostname: node3
    volumes:
      - node3_data:/data

  node4:
    <<: *node-common
    hostname: node4
    volumes:
      - node4_data:/data

volumes:
  node1_data:
  node2_data:
  node3_data:
  node4_data:
```

The same credentials and endpoint list let all four processes form [[RustFS_Cluster_Architecture|one cluster]]. Each node owns one drive. Docker supplies internal name resolution. Only two S3 endpoints and one Console port are published on loopback.

The sample follows `latest`. Record the image digest for repeatable results. Keep the initialized pool layout unchanged.

## 3. Start and check the cluster

```fish
docker compose config -q
docker compose up -d
docker compose ps
docker compose logs --tail=30 node1 node2 node3 node4

curl -i http://127.0.0.1:9100/health
curl -i http://127.0.0.1:9102/health
```

Check readiness on both published nodes as well. Wait for successful responses before writing.

```fish
curl -i http://127.0.0.1:9100/health/ready
curl -i http://127.0.0.1:9102/health/ready
```

If readiness fails, inspect peer names, volume permissions and logs. Preserve `format.json` and the data volumes while diagnosing initialization.

## 4. Test cross-node access

Use a dedicated terminal with no AWS session token. Export the project's temporary credentials.

```fish
set -gx AWS_ACCESS_KEY_ID (string replace 'RUSTFS_ACCESS_KEY=' '' \
    (grep '^RUSTFS_ACCESS_KEY=' .env))
set -gx AWS_SECRET_ACCESS_KEY (string replace 'RUSTFS_SECRET_KEY=' '' \
    (grep '^RUSTFS_SECRET_KEY=' .env))
```

Create the bucket once. On a repeat run, verify that the existing bucket belongs to this lab and skip its creation.

```fish
aws --endpoint-url http://127.0.0.1:9100 --region us-east-1 \
    s3api create-bucket --bucket s3-course-cluster26

printf 'Hello from distributed RustFS\n' > cluster26.txt
aws --endpoint-url http://127.0.0.1:9100 --region us-east-1 \
    s3api put-object \
    --bucket s3-course-cluster26 \
    --key lab/test.txt --body cluster26.txt
```

Download through node 2.

```fish
aws --endpoint-url http://127.0.0.1:9102 --region us-east-1 \
    s3api get-object \
    --bucket s3-course-cluster26 \
    --key lab/test.txt received26.txt

cmp cluster26.txt received26.txt
```

A silent `cmp` with exit status zero confirms identical bytes.

## 5. Remove one entry point

> [!warning] Service interruption
> Ensure all four nodes are healthy and no other experiment uses this lab. Stopping node 1 takes both its S3 endpoint and its drive offline.

```fish
docker compose stop node1
curl -i http://127.0.0.1:9102/health

aws --endpoint-url http://127.0.0.1:9102 --region us-east-1 \
    s3api get-object \
    --bucket s3-course-cluster26 \
    --key lab/test.txt after-stop26.txt

cmp cluster26.txt after-stop26.txt
docker compose start node1
```

Restart node 1 even if GET fails. Check readiness again. In the expected 2 data + 2 parity layout, three surviving shards meet the basic read and write thresholds. A network or metadata problem can still prevent the operation. See [[RustFS_Cluster_Failures_And_Healing|controlled failure tests]].

## 6. Leave a reusable environment

Keep the cluster running for other experiments or run `docker compose down` to remove the containers while retaining named volumes. **Adding `-v` deletes those volumes.** Recreate stopped and removed containers with `docker compose up -d` in the same project.

Close the dedicated shell or erase its temporary variables.

```fish
set -e AWS_ACCESS_KEY_ID
set -e AWS_SECRET_ACCESS_KEY
```

**Verify your result.** Can you identify which port served each operation, why the second endpoint worked and which single hardware fault could still take every node offline?

## Sources

1. [RustFS — Multiple Node Multiple Disk Installation](https://docs.rustfs.com/en/installation/linux/multiple-node-multiple-disk)
2. [RustFS — Docker installation](https://docs.rustfs.com/en/installation/container/docker)
3. [RustFS — EC Configuration (automatic parity)](https://docs.rustfs.com/en/installation/requirement/ec-configuration)
4. [RustFS — Cluster lifecycle operations (immutable layout)](https://github.com/rustfs/rustfs/blob/main/docs/operations/cluster-lifecycle-operations.md)
5. [RustFS — Cluster Compose reference](https://github.com/rustfs/rustfs/blob/main/.docker/compose/docker-compose.cluster.yaml)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
