---
title: "RustFS Site Replication"
aliases:
  - "Two-Site RustFS Lab"
  - "S3: урок 27"
tags:
  - s3
  - rustfs
  - cluster
  - erasure-coding
  - quorum
  - site-replication
  - docker-compose
  - course
---

# RustFS Site Replication

**Site replication** synchronizes objects and supported bucket and identity settings across independent RustFS deployments. Build sites A and B, trace the same 4 MiB object on their separate volumes and measure what happens during an outage.

> [!warning] Resource and verification limits
> The full lab runs **96 RustFS containers plus one tools container** on a single host. All volumes may share one SSD. The original author checked the Compose structure and tested mapping and quorum scripts on a simulated tree. The tools image and live clusters were unverified. Treat Console labels, disk paths, error codes and command output as predictions to check against your build.

## 1. Understand the topology

```mermaid
flowchart LR
    subgraph A["Site A · 48 containers"]
        direction TB
        subgraph A1["Pool 1 · a1-n1 … a1-n24"]
            A1S["3 erasure set × 8 endpoint"]
        end
        subgraph A2["Pool 2 · a2-n1 … a2-n24"]
            A2S["3 erasure set × 8 endpoint"]
        end
    end
    subgraph B["Site B · 48 containers"]
        direction TB
        subgraph B1["Pool 1 · b1-n1 … b1-n24"]
            B1S["3 erasure set × 8 endpoint"]
        end
        subgraph B2["Pool 2 · b2-n1 … b2-n24"]
            B2S["3 erasure set × 8 endpoint"]
        end
    end
    T["tools<br/>aws · rc · labmap<br/>all volumes read-only"]
    A <-->|"site replication<br/>asynchronous"| B
    T -.-> A
    T -.-> B
```

| Component | Full-size lab |
| --- | --- |
| Node | One container with one drive mounted at `/data` |
| Pool | 24 endpoints, for example `http://a1-n{1...24}:9000/data` |
| Erasure set | Eight drives in a pool, three sets per pool |
| Shard | One of eight encoded fragments, assuming four data and four parity |
| Site | 48 nodes sharing credentials and `RUSTFS_VOLUMES` |

Read `a1-n7` as site A, pool 1, node 7. Space-separated pool expressions define separate pools. The generator sets `RUSTFS_ERASURE_SET_DRIVE_COUNT=8` because 24 has several divisors. Preserve the width and endpoint order after initialization. Observe actual set membership and pool choices instead of predicting them from service names.

## 2. Prepare a private copy

Use Linux, Docker Engine with Compose v2, Python 3, OpenSSL and `fish`. Reserve `9100`, `9101`, `9110`, `9111`, `9200`, `9201`, `9210` and `9211`. Stop conflicting labs. Start from the vault root. Copy only scripts and tooling from `Code_examples/s3-course/lesson-27-lab`, leaving the original configuration and any credentials behind.

```fish
set lab ~/s3-course/lesson-27-lab
mkdir -p ~/s3-course
mkdir $lab
```

If the directory already exists, stop and choose an unused directory. Use a unique Compose project name to isolate named volumes from any existing `lesson27` project.

```fish
set src Code_examples/s3-course/lesson-27-lab
cp -R $src/generate.py $src/quorum_demo.py $src/toolbox $lab/
cd $lab
set -gx COMPOSE_PROJECT_NAME rustfs-site-experiment
docker compose ls -a
```

Check that the chosen project name is available. Keep this variable set in every terminal used for this experiment. Generate different keys for A and B and keep `.env` private.

```fish
printf 'A_ACCESS_KEY=lab%s\nA_SECRET_KEY=%s\nB_ACCESS_KEY=lab%s\nB_SECRET_KEY=%s\n' \
    (openssl rand -hex 8) (openssl rand -hex 24) \
    (openssl rand -hex 8) (openssl rand -hex 24) > .env
chmod 600 .env
```

`generate.py` writes `compose.yaml`. For the full deployment run the following commands.

```fish
python3 generate.py
docker compose config -q
docker compose build tools
```

Expect 96 servers, four pools and twelve sets. Successful configuration validation is silent. The `tools` container can resolve internal service names and mounts all volumes read-only at `/v/<node>`. It includes the AWS CLI, RustFS client `rc`, `labmap`, `mkfile` and site-specific `s3a` and `s3b` wrappers.

**Smaller option.** Before starting anything, substitute `python3 generate.py --pools 2 --sets 1 --drives 4` for the generator command. This gives 16 servers. Use `a2-n2` in place of `a2-n9` and choose real node names from the map. For 2+2 coding, read and write thresholds are two and three. Adapt all counts and skip outage steps exceeding the set width.

## 3. Start site A

```fish
docker compose --profile a up -d
docker compose --profile a ps | wc -l
```

```fish
while not docker compose exec tools labmap ready a
    sleep 5
end
```

Expect two pools with 24 of 24 endpoints ready in each. Check host memory before adding B. If readiness stalls, interrupt the loop and inspect logs.

```fish
docker stats --no-stream --format '{{.Name}}\t{{.MemUsage}}' | head -5
```

```fish
docker compose logs --tail=40 a1-n1
```

Open [Console A](http://127.0.0.1:9101) or [its second entry point](http://127.0.0.1:9111) using A's credentials from `.env`. Expect 48 drives and two pools on the Rebalance page. Defer rebalancing until the mapping tests finish.

The supplied `lab-aliases` script registers both sites. While B is offline, register only A.

```fish
docker compose exec tools sh -c 'rc alias set site-a http://a1-n1:9000 "$A_ACCESS_KEY" "$A_SECRET_KEY" --region us-east-1 --bucket-lookup path'
docker compose exec tools rc admin info cluster site-a
docker compose exec tools rc admin pool list site-a
```

Check for the two endpoint expressions beginning with `a1-n` and `a2-n`.

## 4. Locate shards

### One object

Predict the fragment count and size before running the following commands.

```fish
docker compose exec tools s3a s3api create-bucket --bucket lab
docker compose exec tools mkfile big1.bin 4
docker compose exec tools s3a s3api put-object --bucket lab --key demo/big1.bin --body /work/big1.bin
docker compose exec tools labmap where a lab demo/big1.bin --size 4194304
```

With 4+4 coding, expect roughly 1 MiB on each of eight endpoints in a single pool, about 8 MiB in total. `labmap where` reports the files it sees, including metadata. See [[RustFS_Physical_Storage|physical storage]] for why totals vary.

Read through another node and compare the bytes.

```fish
docker compose exec -e ENTRY_A=a2-n9 tools s3a s3api get-object --bucket lab --key demo/big1.bin /work/got.bin
docker compose exec tools cmp /work/big1.bin /work/got.bin
```

### Forty keys

```fish
docker compose exec tools sh -c 'mkfile one.bin 1 >/dev/null; for i in $(seq 1 40); do s3a s3api put-object --bucket lab --key spread/obj-$i.bin --body /work/one.bin >/dev/null; done; echo done'
docker compose exec tools labmap map a lab --keys 2
```

`labmap map` infers groups from co-occurring object directories with `xl.meta`. Look for three disjoint groups of eight per pool. Overlapping membership can merge groups. Too few observed keys, incomplete writes or layout changes can also distort the result. Compare with administrative information before drawing conclusions.

| Observation | Measured result |
| --- | --- |
| Sets in pools 1 and 2 | |
| Endpoints per observed set | |
| Consecutive node numbers within each set? | |
| Objects per pool and relative drive usage | |
| Stored size divided by original size for `big1.bin` | |

Upload about 5 MiB in the Object Browser to `lab` under `console/upload1.bin`. Run `docker compose exec tools labmap where a lab console/upload1.bin`. Does the browser upload show the same set width as the CLI upload?

## 5. Test quorum inside one set

For the full lab, $K=M=4$. Reconstruction needs four good shards and [[RustFS_Consistency_And_Quorum|write quorum]] requires five confirmations. Reads also need consistent metadata and a reachable entry point.

| Nodes stopped in this set | Live | Read threshold met? | Write threshold met? |
| --- | ---: | --- | --- |
| 0–3 | 8–5 | Yes | Yes |
| 4 | 4 | Yes | No |
| 5–8 | 3–0 | No | No |

### Manual outage

> [!warning] These steps interrupt nodes
> Use the disposable lab only. Record the services to restart. Wait for all nodes to recover between trials.

Run `docker compose exec tools labmap where a lab demo/big1.bin`. Replace the three example names below with actual members of the observed set. Pick a live entry node outside that set.

```fish
docker compose exec tools labmap where a lab demo/big1.bin
docker compose --profile a stop a1-n3 a1-n9 a1-n14
```

```fish
docker compose exec -e ENTRY_A=a2-n9 tools s3a s3api get-object --bucket lab --key demo/big1.bin /work/got2.bin
docker compose exec tools cmp /work/big1.bin /work/got2.bin
```

Five shards should still support GET. Restart the selected nodes immediately with `docker compose --profile a start a1-n3 a1-n9 a1-n14`, substituting your actual names. Confirm readiness again.

### Automated outage

Preview the victims first. The host script `quorum_demo.py` obtains them from the observed map and chooses another node for requests.

```fish
python3 quorum_demo.py --cluster a --bucket lab --key demo/big1.bin --size 4194304 --dry-run
```

Once the plan matches the lab, run the test. It stops nodes one at a time, reads the known object and attempts 60 new writes at each step. It attempts to restart stopped services on exit. Independently verify readiness afterward.

```fish
python3 quorum_demo.py --cluster a --bucket lab --key demo/big1.bin --size 4194304
```

| Stopped | Live | GET | PUT successes out of 60 | Errors |
| ---: | ---: | --- | --- | --- |
| 0 | 8 | | | |
| 3 | 5 | | | |
| 4 | 4 | | | |
| 5 | 3 | | | |

Which threshold failed first? The known GET targets one set. New keys can land in any of six sets. If placement were uniform and only one set rejected writes, roughly ten out of sixty might fail. Record the actual outcome, including zero or sixty failures. Check routing, placement and cluster-wide readiness before explaining it.

Repeat manually with the Console open. At three stopped nodes, look for 45 online drives and download the known key. At four, upload a new key and record whether it succeeds. At five, retry the known key. Switch consoles if your entry node stops. Restore all selected nodes and check for [[RustFS_Cluster_Failures_And_Healing|background repairs]].

**Optional cleanup deletes test keys** outside the three excluded prefixes in `lab`. Verify the bucket contains only this exercise's data.

```fish
docker compose exec tools s3a s3 rm s3://lab/ --recursive --exclude "demo/*" --exclude "spread/*" --exclude "console/*"
```

## 6. Pair two empty sites

```fish
docker compose --profile b up -d
while not docker compose exec tools labmap ready b
    sleep 5
end
```

Open [Console B](http://127.0.0.1:9201) or [its alternate](http://127.0.0.1:9211). Use the B credentials. Confirm the site has its own 48 drives and no `lab` bucket.

> [!warning] The next command removes the entire test bucket on A
> Save the observation tables first. Verify the bucket contains no data you need.

```fish
docker compose exec tools s3a s3 rb s3://lab --force
docker compose exec tools s3b s3 ls
```

Confirm both sites are empty. Internal addresses `http://a1-n1:9000` and `http://b1-n1:9000` use Docker DNS, so leave loopback replication disabled. Register all sites in a single add operation.

```fish
docker compose exec tools lab-aliases
docker compose exec tools rc ready site-a
docker compose exec tools rc ready site-b
docker compose exec tools rc admin replicate add site-a site-b
docker compose exec tools rc admin replicate info site-a
docker compose exec tools rc admin replicate info site-b
docker compose exec tools rc admin replicate status site-a
```

Record both deployment IDs from `info`. On timeout inspect the existing configuration before retrying. Each lab site uses one entry node for replication. In a real deployment use a stable, highly available address. Leave both entry nodes online during the following normal transfers.

## 7. Observe replication in both directions

```fish
docker compose exec tools s3a s3api create-bucket --bucket shared
docker compose exec tools s3b s3api list-buckets
docker compose exec tools s3a s3api get-bucket-versioning --bucket shared
docker compose exec tools mkfile rep1.bin 4
docker compose exec tools s3a s3api put-object --bucket shared --key rep/rep1.bin --body /work/rep1.bin
```

Allow time for the new bucket and object to arrive. Check versioning on both sides. Ten seconds is an initial observation interval, not a delivery guarantee.

```fish
sleep 10
docker compose exec tools s3b s3api head-object --bucket shared --key rep/rep1.bin
docker compose exec tools s3b s3api get-object --bucket shared --key rep/rep1.bin /work/rep1.fromB.bin
docker compose exec tools cmp /work/rep1.bin /work/rep1.fromB.bin
docker compose exec tools rc admin replicate status site-a --buckets
docker compose exec tools rc admin replicate status site-a --metrics
```

Expect the destination bucket to appear automatically and `cmp` to exit successfully. Check status and retry the read if delivery is still pending.

```fish
docker compose exec tools labmap where a shared rep/rep1.bin --size 4194304
docker compose exec tools labmap where b shared rep/rep1.bin --size 4194304
```

Replication transfers the **logical object**. Each site encodes it independently. Pool and endpoint numbers can differ or happen to coincide. With identical geometry, individual shard sizes should be comparable.

| Observation | A | B |
| --- | --- | --- |
| Pool holding `rep1.bin` | | |
| Endpoint names | | |
| Shard size | | |
| Delivery delay | Source | |

Reverse direction and repeat using the two browser consoles.

```fish
docker compose exec tools s3b s3api put-object --bucket shared --key rep/from-b.bin --body /work/rep1.bin
sleep 10
docker compose exec tools s3a s3api head-object --bucket shared --key rep/from-b.bin
```

### Interrupt B and observe catch-up

Stop only B's server services. An unrestricted profile stop can also stop the shared `tools` container needed to write to A.

```fish
set b_nodes (docker compose --profile b config --services | string match -r '^b[0-9]+-n[0-9]+$')
echo (count $b_nodes)
```

Confirm 48 services for the full lab or eight for the smaller one. If this list is empty or incorrect, stop here.

```fish
docker compose --profile b stop $b_nodes
docker compose exec tools s3a s3api put-object --bucket shared --key rep/while-b-down-1.bin --body /work/rep1.bin
docker compose exec tools s3a s3api put-object --bucket shared --key rep/while-b-down-2.bin --body /work/rep1.bin
docker compose exec tools rc admin replicate status site-a --metrics
```

Bring B back and look for both test keys.

```fish
docker compose --profile b start $b_nodes
while not docker compose exec tools labmap ready b
    sleep 5
end
sleep 30
docker compose exec tools s3b s3api list-objects-v2 --bucket shared --prefix rep/
```

If the objects remain absent, inspect replication metrics and connectivity. In this disposable lab only, after confirming the destination deployment ID from `rc admin replicate info site-a`, start a resynchronization. This initiates data transfer to the selected site.

```fish
read -P 'Site B deployment ID: ' site_b_id
```

```fish
docker compose exec tools rc admin replicate resync start site-a --site "$site_b_id" --yes
docker compose exec tools rc admin replicate resync status site-a --site "$site_b_id"
```

Site replication does not redirect client traffic, change DNS or restart applications. Plan failover separately. Compare with [[S3_Bucket_Replication|one-way bucket replication]].

### Optional identity and rebalance checks

Use `docker compose exec tools rc admin user --help` and `docker compose exec tools rc admin policy --help` to inspect support for identity and access management (IAM). Create a disposable user on A, look it up on B, then remove only that test identity and verify propagation.

With two active pools and no decommission in progress, compare `docker compose exec tools labmap map a shared` before and after **Start Rebalance** on A. Rebalance can move stored data and consume significant resources. Keep the test small and record bytes and objects moved per pool.

## Troubleshooting

| Symptom | Investigation |
| --- | --- |
| Slow readiness | Check `docker compose logs --tail=60 a1-n1`. Discovery across 48 services can take minutes. |
| `PoolTopologyMismatch` | Compare the ordered volume expressions on all nodes with the initialized layout. Preserve `format.json`. |
| Unexpected groups | Verify `RUSTFS_ERASURE_SET_DRIVE_COUNT` and inspect startup messages and sample coverage. |
| Object missing from map | Compare S3 HEAD with `docker compose exec tools labmap tree a1-n1 --depth 4`. Confirm paths match this build. |
| Low memory | Use the smaller topology in a fresh project with new volumes. |
| Tools build fails on ARM64 | Check the release asset name and `RC_VERSION` build argument against the RustFS CLI release. |
| Sites fail to pair | Check both aliases, readiness and replication information before retrying. |
| Occupied port | Adjust the `ports` function in the private copy of `generate.py` and regenerate before startup. |

## Shutdown and self-check

Keep the same Compose project name. Stop both profiles while preserving data.

```fish
docker compose --profile a --profile b stop
```

> [!warning] Permanent deletion
> Only for complete disposal, the following removes the project's containers and all named volumes, including 96 storage volumes in the full lab.

```fish
docker compose --profile a --profile b down -v
```

Can you explain why one degraded set may reject only some writes, why the same key can occupy different drives at each site and why both replicas remain vulnerable to loss of the shared SSD?

## Sources

1. [RustFS — CLI Reference (space-separated pools)](https://docs.rustfs.com/reference/cli)
2. [RustFS — Cluster Lifecycle Operations (set width, quorum, rebalance, decommission)](https://docs.rustfs.com/en/operations/cluster-lifecycle)
3. [RustFS — EC Configuration (automatic parity for eight drives)](https://docs.rustfs.com/installation/requirement/ec-configuration)
4. [RustFS — Site Replication](https://docs.rustfs.com/operations/high-availability/site-replication)
5. [RustFS — CLI Client (rc)](https://docs.rustfs.com/en/operations/rc)
6. [RustFS — Pool Decommission and Rebalance](https://docs.rustfs.com/operations/decommission)
7. [RustFS — Architecture (set, drive, node)](https://docs.rustfs.com/concepts/architecture)

The original lab references were checked on 2026-10-29. Verify version-specific behavior against your deployed build.
