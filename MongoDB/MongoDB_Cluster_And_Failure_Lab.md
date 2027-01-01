---
title: "MongoDB Sharded Cluster and Failure Lab"
aliases:
  - "MongoDB Cluster and Failure Lab"
  - "MongoDB Failover with Docker Compose and Python"
tags:
  - mongodb
  - nosql
  - sharding
  - replication
  - docker
  - python
  - chaos-testing
  - practice
---

# MongoDB Sharded Cluster and Failure Lab

Build a local MongoDB 8 cluster with Docker Compose, then use Python to stop selected containers and observe elections, routing, reads, and writes. Start by predicting what happens to `labdb.orders` when one secondary goes offline and when two members of the same replica set go offline.

For background, see [[MongoDB_Architecture_And_CRUD|MongoDB architecture and CRUD]]. Jump to [[#3. Compare the failure scenarios|the failure scenarios]], [[#How Compose starts the cluster|the startup sequence]], or [[#Complete Compose file|the complete Compose file]].

## 1. Identify the cluster components

```text
                           Python / mongosh / Compass
                                      |
                    +-----------------+-----------------+
                    |                                   |
           localhost:27017                     localhost:27018
                    |                                   |
                 mongos1                             mongos2
                    |                                   |
                    +-----------------+-----------------+
                                      |
                                  configrs
                        +-------------+-------------+
                        |             |             |
                  configsvr1    configsvr2    configsvr3
                  PRIMARY/SEC   PRIMARY/SEC   PRIMARY/SEC
                                      |
                      +---------------+---------------+
                      |                               |
                   shard1rs                        shard2rs
             +---------+---------+          +---------+---------+
             |         |         |          |         |         |
          shard1a   shard1b   shard1c    shard2a   shard2b   shard2c
           P / S     P / S     P / S      P / S     P / S     P / S
```

The diagram groups services by role. The routers consult `configrs` for routing metadata and send application requests directly to the relevant shards. Each shard has three data-bearing members, one primary (P) and two secondaries (S) when healthy. The primary can change after an election.

Compose defines 16 services. Eleven run continuously, including nine `mongod` processes and two `mongos` routers.

| Group | Containers | Count | Role |
| --- | --- | ---: | --- |
| Routers | `mongos1`, `mongos2` | 2 | Entry points for Python, `mongosh`, and Compass |
| Config servers | `configsvr1`, `configsvr2`, `configsvr3` | 3 | Store cluster metadata in `configrs` |
| Shard 1 | `shard1a`, `shard1b`, `shard1c` | 3 | Replicate one share of the application data in `shard1rs` |
| Shard 2 | `shard2a`, `shard2b`, `shard2c` | 3 | Replicate the other share in `shard2rs` |

Five containers perform one-time setup. **`Exited (0)` means success** for each of these jobs.

| Job | Task |
| --- | --- |
| `keyfile-init` | Copy the shared keyfile and set its permissions |
| `init-configrs` | Run `rs.initiate()` for `configrs` |
| `init-shard1` | Run `rs.initiate()` for `shard1rs` |
| `init-shard2` | Run `rs.initiate()` for `shard2rs` |
| `init-cluster` | Register both shards and create the administrator |

## 2. Start the local cluster

Use Docker Compose, OpenSSL, and Python 3 with `venv` and `pip`. From the vault root, enter the directory containing `docker-compose.yaml`. The project already includes the [[#Complete Compose file|configuration reproduced below]].

```bash
cd Code_examples/mongo_lab
```

### Choose the connection settings

The lab uses these defaults. To override them, export matching values before the first startup and keep them available to Python. Changing the variables later does not reset an existing administrator’s password.

```bash
export MONGO_HOSTS="localhost:27017,localhost:27018"
export MONGO_ADMIN_USER=admin
export MONGO_ADMIN_PASSWORD=admin
```

### Generate the keyfile and start the services

> [!warning] Generate the keyfile only once
> The redirect overwrites `secrets/mongo-keyfile`. If this cluster already has a keyfile, reuse it and skip the next block.

```bash
mkdir -p secrets
openssl rand -base64 756 > secrets/mongo-keyfile
```

Compose now prepares the shared copy of the keyfile, starts the replica sets, initializes the routers, registers the shards, and creates the administrator.

```bash
docker compose up -d
docker compose ps -a
```

Wait for the eleven long-running services to become healthy and the five jobs to exit successfully. If a job fails, inspect its logs with `docker compose logs <service>`. For example, a missing or empty keyfile blocks all nine `mongod` processes at `keyfile-init`.

## 3. Compare the failure scenarios

The `mongo_lab` project uses a **canary** to test the application path. It writes a small document through `mongos` and tries to read it back. Compare this result with the replica set state reported by `db.hello()` on individual nodes.

```text
mongo_lab/
├── docker-compose.yaml  # Cluster services
├── config.py            # Connection, topology, service names, and ports
├── cluster_ctl.py       # Compose stop/start and db.hello() polling
├── mongo_ops.py         # Indexes, create/read/update/delete, sharding, and canary tests
├── scenarios.py         # Baseline and six failures
├── run_lab.py           # Initial checks, scenarios, and final report
└── requirements.txt
```

### Run the experiment

> [!warning] Use an isolated lab cluster
> The script writes test data and deliberately stops containers, including an entire shard. Check that the Compose project and the Python connection settings point to the same local lab.

Run these commands in **fish**, starting in `Code_examples`. If you are already in `Code_examples/mongo_lab`, skip the first line. In Bash, use `source .venv/bin/activate` for activation.

```fish
cd mongo_lab
python3 -m venv .venv && source .venv/bin/activate.fish
pip install -r requirements.txt
python3 run_lab.py
```

### Check the baseline

Before stopping any service, `run_lab.py` performs these checks.

1. Wait for all members to respond and for each of the three replica sets to report a primary.
2. Connect through both routers using `localhost:27017,localhost:27018` and issue a ping.
3. Call `ensure_sharded_collection` to create an ascending index on `customerId`, enable sharding on `labdb`, and request a hashed shard key of `{customerId: "hashed"}` for `labdb.orders`. The application chooses the shard key. Compose only sets up the infrastructure, so the earlier `test_mongo.py` example leaves `shop.users` unsharded on one shard.
4. If the collection has fewer than 50 documents, insert 200 orders with random `customerId` values. For this initially empty collection, MongoDB can split the hashed key space into chunks across both shards before inserts begin.
5. Inspect the per-shard counts from `$collStats`, the PyMongo equivalent here of checking `getShardDistribution()` in `mongosh`. Look for documents on both shards. Then check that `find()` returns orders for a sampled `customerId`.

### Predict the results

| # | Scenario | Services stopped | Expected behavior |
| ---: | --- | --- | --- |
| 0 | `baseline` | None | The canary succeeds and both shards hold data. |
| 1 | `kill_one_secondary` | One secondary in `shard1rs` | Two of three votes remain. The primary stays in place and reads and writes continue. |
| 2 | `kill_primary` | Current primary of `shard1rs` | The two survivors elect a primary. Writes to this shard can time out during the election. The script tests the canary after waiting for a primary. |
| 3 | `kill_majority` | Primary and one secondary in `shard1rs` | One vote cannot elect a primary. Writes to this shard fail. The surviving secondary may still serve `secondaryPreferred` reads. |
| 4 | `kill_whole_shard` | All of `shard2rs` | A key routed to `shard1` still works. A key routed to `shard2` fails. An unfiltered `count_documents({})` needs both shards and should fail. |
| 5 | `kill_config_majority` | Two config servers | Cached routing metadata may keep existing operations working. Creating new sharding metadata with `enableSharding` should fail. |
| 6 | `kill_one_mongos` | `mongos2` | The driver can select the other router because the connection string includes both. |

The original lab estimates about 10–12 seconds for an election. Treat this as an observation to compare with the report. `electionTimeoutMillis` affects failure detection and does not set an upper bound on recovery.

### Interpret the report

For each failure, compare the initial state from `ctl.print_cluster_report()` with the state after `ctl.compose_stop(...)`. The script uses `ctl.wait_for(...)` where needed to observe changes such as the loss or election of a primary. It prints the outcome of the canary or a scenario-specific operation, restarts stopped containers with `ctl.compose_start(...)`, and checks recovery before moving on.

**Check which shard the operation needs.** The canary always writes with `customerId: "canary"`. A successful canary can hit the healthy shard while the other has lost its majority. The `secondaryPreferred` canary also requires a write, so its failure alone cannot establish that a read from the surviving secondary would fail. An unfiltered count tests a different condition because `mongos` must collect responses from all targeted shards.

Use the final report to explain why losing a secondary, losing a majority, and losing a router have different consequences. Confirm that all three replica sets have a primary again.

## How Compose starts the cluster

`depends_on` gates each step. The `service_healthy` condition waits for a successful health check, while `service_completed_successfully` waits for a one-time job to exit with code 0.

```text
docker compose up -d
        |
        v
keyfile-init
        |
        | exit 0
        v
+-------------------- 9 mongod ----------------------+
| configsvr1 configsvr2 configsvr3                   |
| shard1a shard1b shard1c                            |
| shard2a shard2b shard2c                            |
+----------------------------------------------------+
        |
        | healthcheck -> healthy
        v
+---------------- bootstrap replica sets ------------+
| init-configrs -> rs.initiate(configrs)              |
| init-shard1   -> rs.initiate(shard1rs)              |
| init-shard2   -> rs.initiate(shard2rs)              |
+----------------------------------------------------+
        |
        | wait for a PRIMARY
        v
      mongos1
        |
        | healthy
        v
      mongos2
        |
        | healthy
        v
    init-cluster
        |
        +-> addShard(shard1rs)
        +-> addShard(shard2rs)
        +-> createUser(admin)
        |
        v
      READY
```

### Shared settings for all nine servers

```yaml
x-mongod-common: &mongod-common
  image: mongo:8
  restart: unless-stopped
  networks: [mongo-cluster]
  depends_on:
    keyfile-init:
      condition: service_completed_successfully
```

The `x-` prefix marks a reusable Compose extension. YAML gives the mapping an anchor with `&mongod-common`. Each server imports the image, restart policy, network, and keyfile dependency with `<<: *mongod-common`. Explicit service keys take precedence as whole values. Here `command`, `volumes`, and `healthcheck` add settings absent from the anchor.

With `restart: unless-stopped`, Docker can restart a crashed process or bring the service back after a daemon restart. A deliberate `docker compose stop` leaves the container down until an explicit start. This lets the lab control the duration of an outage.

### Prepare the shared keyfile

```yaml
keyfile-init:
  image: mongo:8
  user: root
  entrypoint:
    - /bin/sh
    - -ec
    - |
      cp /keyfile-src/mongo-keyfile /keyfile/mongo-keyfile
      chown "$(id -u mongodb):$(id -g mongodb)" /keyfile/mongo-keyfile
      chmod 0400 /keyfile/mongo-keyfile
      test -s /keyfile/mongo-keyfile
      echo "keyfile ready"
  volumes:
    - ./secrets/mongo-keyfile:/keyfile-src/mongo-keyfile:ro
    - mongo_keyfile:/keyfile
  restart: "no"
```

1. The job runs as `root` so it can change file ownership. The shell reads the command from the next argument (`-c`) and stops on a failed command (`-e`). YAML’s `|` preserves the script’s line breaks.
2. A read-only bind mount supplies the host file. The script copies it into `mongo_keyfile` and sets ownership inside the container. Host-side ownership and permission changes may not carry across a bind mount, particularly on Docker Desktop.
3. `id -u mongodb` and `id -g mongodb` resolve the user and group IDs in the image. An earlier version assumed `999`, which could change with the image. Mode `0400` gives read access only to the owner.
4. `test -s` requires a nonempty file. If the copy yields zero bytes, the job fails and no server starts. The other services mount the prepared volume read-only.

The jobs use `restart: "no"`. A failed job remains visible in `docker compose ps -a`.

### Start the config servers

```yaml
configsvr1:
  <<: *mongod-common
  command:
    mongod
    --configsvr
    --replSet configrs
    --port 27019
    --bind_ip_all
    --keyFile /etc/mongo-keyfile-dir/mongo-keyfile
  volumes:
    - mongo_keyfile:/etc/mongo-keyfile-dir:ro
    - configsvr1_data:/data/configdb
  healthcheck:
    test: ["CMD","mongosh","--quiet","--host","127.0.0.1","--port","27019",
           "--eval","db.adminCommand({ping:1}).ok"]
    interval: 5s
    timeout: 5s
    retries: 20
    start_period: 10s
```

- `--configsvr` assigns the config server role. The replica set cannot include arbiters or delayed members.
- `--replSet configrs` must match the set name on all three servers and the `_id` passed to `rs.initiate()`.
- `--port 27019` distinguishes config servers in logs from shard servers on `27018` and routers on `27017`. `--bind_ip_all` listens on the container interfaces. Compose publishes no config server port on the host.
- `--keyFile` points to the prepared key inside the container. Members use it for internal authentication, and clients must authenticate for protected operations.
- `configsvr1_data` mounts at `/data/configdb`. Ordinary shard servers use `/data/db`.

The health check runs `mongosh` against `127.0.0.1:27019`, overriding its default port of `27017`. It sends `ping` at five-second intervals with a five-second timeout, a ten-second startup grace period, and 20 retries. This allows roughly two minutes for slow startup if checks fail quickly. The other two config servers use their own service names and volumes.

### Initialize the replica sets

This abbreviated sketch shows the control flow. Use the [[#Complete Compose file|complete file]] for runnable YAML and member lists.

```text
init-configrs:
  image: mongo:8
  network_mode: "service:configsvr1"
  depends_on:
    configsvr1: { condition: service_healthy }
    configsvr2: { condition: service_healthy }
    configsvr3: { condition: service_healthy }
  volumes:
    - bootstrap_state:/bootstrap
  entrypoint: [/bin/sh, -ec, |
    if [ -f /bootstrap/configrs.done ]; then exit 0; fi
    mongosh --quiet --host 127.0.0.1 --port 27019 --eval '
      try { rs.status(); } catch (e) {
        if (e.codeName !== "NotYetInitialized") { throw e; }
        rs.initiate({ _id: "configrs", configsvr: true, members: [...] });
      }
      while (true) {
        try {
          if (rs.status().members.some(m => m.stateStr === "PRIMARY")) break;
        } catch (e) {}
        sleep(1000);
      }
    '
    touch /bootstrap/configrs.done
  ]
  restart: "no"
```

1. `init-configrs` waits for all three config servers to answer `ping`. It shares the network namespace of `configsvr1` through `network_mode: "service:configsvr1"`. Its loopback address reaches that server without a separate network interface, service name lookup, or `networks` entry.
2. The job checks `/bootstrap/configrs.done` on the persistent `bootstrap_state` volume. A completed setup exits with code 0 on subsequent starts. This avoids running `rs.initiate()` again on a set whose data survived a reboot.
3. If the marker is missing, `rs.status()` checks whether the set already exists. Only `NotYetInitialized` triggers `rs.initiate()`. Other errors, including connection errors in this first check, propagate and fail the job.
4. The loop polls `rs.status().members` every second until it sees `PRIMARY`. Elections take time. Writing the marker immediately after `rs.initiate()` could let a router start too early.
5. After a primary appears, `touch /bootstrap/configrs.done` records success.

The two shard jobs follow the same sequence. `init-shard1` shares the namespace of `shard1a` and initializes `shard1rs`. `init-shard2` uses `shard2a` and `shard2rs`. Both use port `27018` and list their own three members.

### Store application data on the shards

```yaml
command:
  mongod
  --shardsvr
  --replSet shard1rs
  --port 27018
  --bind_ip_all
  --keyFile /etc/mongo-keyfile-dir/mongo-keyfile
volumes:
  - mongo_keyfile:/etc/mongo-keyfile-dir:ro
  - shard1a_data:/data/db
```

The `--shardsvr` flag identifies a server as a shard member for registration, routing, and cluster consistency checks. It does not itself distribute documents. All six shard members use the shared keyfile, a `ping` health check, and a dedicated data volume.

### Route requests through two mongos processes

```yaml
mongos1:
  image: mongo:8
  restart: unless-stopped
  networks: [mongo-cluster]
  command:
    mongos
    --configdb configrs/configsvr1:27019,configsvr2:27019,configsvr3:27019
    --bind_ip_all
    --port 27017
    --keyFile /etc/mongo-keyfile-dir/mongo-keyfile
  volumes:
    - mongo_keyfile:/etc/mongo-keyfile-dir:ro
  ports:
    - "127.0.0.1:27017:27017"
  depends_on:
    init-configrs: { condition: service_completed_successfully }
    init-shard1: { condition: service_completed_successfully }
    init-shard2: { condition: service_completed_successfully }
```

Each router runs `mongos` and stores no application data. The `--configdb` argument identifies the config server replica set and supplies seed addresses. Listing all three gives the router multiple ways to reach the set. A wrong set name or unreachable seeds can prevent startup.

`mongos1` waits for all three replica set jobs to complete so it can contact an initialized config server set. `mongos2` waits for `mongos1` to become healthy. This staggers the initial connections, and both routers can then operate independently.

| Router | Host binding | Container port |
| --- | --- | ---: |
| `mongos1` | `127.0.0.1:27017` | 27017 |
| `mongos2` | `127.0.0.1:27018` | 27017 |

Both host bindings use loopback. The second router’s host port happens to equal the internal port of the shard servers.

### Register the shards and create the administrator

```yaml
init-cluster:
  image: mongo:8
  network_mode: "service:mongos1"
  environment:
    MONGO_ADMIN_USER: ${MONGO_ADMIN_USER:-admin}
    MONGO_ADMIN_PASSWORD: ${MONGO_ADMIN_PASSWORD:-admin}
  depends_on:
    mongos1: { condition: service_healthy }
    mongos2: { condition: service_healthy }
  entrypoint: [ ... addShard x2, then createUser ... ]
  restart: "no"
```

`init-cluster` shares the network namespace of `mongos1` and connects to `127.0.0.1:27017` once both routers are healthy. The abbreviated entry point represents three operations.

1. Register `shard1rs` as `shard1` with `db.adminCommand({addShard: "shard1rs/shard1a:27018,shard1b:27018,shard1c:27018", name: "shard1"})`. Listing all three members avoids relying on a single seed.
2. Register `shard2rs` as `shard2` in the same way. Each command checks `result.ok`. On failure, `quit(1)` signals an unsuccessful job to Compose and any dependent service waiting for successful completion.
3. Create the first administrator through the local connection while the **localhost exception** still applies. The job then writes `/bootstrap/cluster.done`.

Compose resolves `${MONGO_ADMIN_USER:-admin}` from the host environment or `.env` and falls back to `admin` for an unset or empty value. The password uses the same fallback, which explains the `admin`/`admin` defaults in `test_mongo.py`.

The earlier manual setup also created `app_user`. This file creates only the administrator with the `root` role. For an application outside the lab, create a separate user with `readWrite` on the specific database it needs.

### Keep data and setup state across restarts

```yaml
networks:
  mongo-cluster:
    driver: bridge

volumes:
  mongo_keyfile:
  bootstrap_state:
  configsvr1_data: {}  # repeat for all nine members
```

The `mongo-cluster` bridge network lets Docker resolve service names such as `shard1a` and `configsvr2`. The replica set and cluster initialization jobs reuse existing network namespaces.

| Volume | Persistent contents |
| --- | --- |
| `bootstrap_state` | Completion markers for the replica sets and cluster |
| `mongo_keyfile` | Shared keyfile with the ownership and permissions set by the job |
| Nine per-member volumes | Data for the three config servers and six shard members |

## Complete Compose file

The full configuration corresponds to `Code_examples/mongo_lab/docker-compose.yaml`. The shorter excerpts above explain individual settings.

```yaml
# docker-compose.yml

x-mongod-common: &mongod-common
  image: mongo:8
  restart: unless-stopped
  networks: [mongo-cluster]
  depends_on:
    keyfile-init:
      condition: service_completed_successfully


services:

  # ============================================================
  # KEYFILE
  # ============================================================

  keyfile-init:
    image: mongo:8
    user: root

    entrypoint:
      - /bin/sh
      - -ec
      - |
        cp /keyfile-src/mongo-keyfile /keyfile/mongo-keyfile

        chown "$(id -u mongodb):$(id -g mongodb)" \
          /keyfile/mongo-keyfile

        chmod 0400 /keyfile/mongo-keyfile

        test -s /keyfile/mongo-keyfile

        echo "keyfile ready"

    volumes:
      - ./secrets/mongo-keyfile:/keyfile-src/mongo-keyfile:ro
      - mongo_keyfile:/keyfile

    restart: "no"


  # ============================================================
  # CONFIG SERVER REPLICA SET
  # ============================================================

  configsvr1:
    <<: *mongod-common

    command:
      mongod
      --configsvr
      --replSet configrs
      --port 27019
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - configsvr1_data:/data/configdb

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27019",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  configsvr2:
    <<: *mongod-common

    command:
      mongod
      --configsvr
      --replSet configrs
      --port 27019
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - configsvr2_data:/data/configdb

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27019",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  configsvr3:
    <<: *mongod-common

    command:
      mongod
      --configsvr
      --replSet configrs
      --port 27019
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - configsvr3_data:/data/configdb

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27019",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  # ============================================================
  # CONFIG RS BOOTSTRAP
  #
  # Shares a network namespace with configsvr1.
  # So 127.0.0.1:27019 == configsvr1:27019
  # ============================================================

  init-configrs:
    image: mongo:8

    network_mode: "service:configsvr1"

    depends_on:
      configsvr1:
        condition: service_healthy
      configsvr2:
        condition: service_healthy
      configsvr3:
        condition: service_healthy

    volumes:
      - bootstrap_state:/bootstrap

    entrypoint:
      - /bin/sh
      - -ec
      - |
        if [ -f /bootstrap/configrs.done ]; then
          echo "configrs already initialized"
          exit 0
        fi

        echo "Initializing configrs..."

        mongosh \
          --quiet \
          --host 127.0.0.1 \
          --port 27019 \
          --eval '
            try {
              rs.status();
              print("configrs already exists");
            } catch (e) {
              if (e.codeName !== "NotYetInitialized") {
                throw e;
              }

              printjson(
                rs.initiate({
                  _id: "configrs",
                  configsvr: true,
                  members: [
                    {
                      _id: 0,
                      host: "configsvr1:27019"
                    },
                    {
                      _id: 1,
                      host: "configsvr2:27019"
                    },
                    {
                      _id: 2,
                      host: "configsvr3:27019"
                    }
                  ]
                })
              );
            }

            while (true) {
              try {
                const s = rs.status();

                if (
                  s.members &&
                  s.members.some(
                    m => m.stateStr === "PRIMARY"
                  )
                ) {
                  print("configrs PRIMARY ready");
                  break;
                }
              } catch (e) {}

              sleep(1000);
            }
          '

        touch /bootstrap/configrs.done

        echo "configrs initialized"

    restart: "no"


  # ============================================================
  # SHARD 1
  # ============================================================

  shard1a:
    <<: *mongod-common

    command:
      mongod
      --shardsvr
      --replSet shard1rs
      --port 27018
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - shard1a_data:/data/db

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27018",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  shard1b:
    <<: *mongod-common

    command:
      mongod
      --shardsvr
      --replSet shard1rs
      --port 27018
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - shard1b_data:/data/db

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27018",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  shard1c:
    <<: *mongod-common

    command:
      mongod
      --shardsvr
      --replSet shard1rs
      --port 27018
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - shard1c_data:/data/db

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27018",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  init-shard1:
    image: mongo:8

    network_mode: "service:shard1a"

    depends_on:
      shard1a:
        condition: service_healthy
      shard1b:
        condition: service_healthy
      shard1c:
        condition: service_healthy

    volumes:
      - bootstrap_state:/bootstrap

    entrypoint:
      - /bin/sh
      - -ec
      - |
        if [ -f /bootstrap/shard1rs.done ]; then
          echo "shard1rs already initialized"
          exit 0
        fi

        echo "Initializing shard1rs..."

        mongosh \
          --quiet \
          --host 127.0.0.1 \
          --port 27018 \
          --eval '
            try {
              rs.status();
              print("shard1rs already exists");
            } catch (e) {
              if (e.codeName !== "NotYetInitialized") {
                throw e;
              }

              printjson(
                rs.initiate({
                  _id: "shard1rs",
                  members: [
                    {
                      _id: 0,
                      host: "shard1a:27018"
                    },
                    {
                      _id: 1,
                      host: "shard1b:27018"
                    },
                    {
                      _id: 2,
                      host: "shard1c:27018"
                    }
                  ]
                })
              );
            }

            while (true) {
              try {
                const s = rs.status();

                if (
                  s.members &&
                  s.members.some(
                    m => m.stateStr === "PRIMARY"
                  )
                ) {
                  print("shard1rs PRIMARY ready");
                  break;
                }
              } catch (e) {}

              sleep(1000);
            }
          '

        touch /bootstrap/shard1rs.done

        echo "shard1rs initialized"

    restart: "no"


  # ============================================================
  # SHARD 2
  # ============================================================

  shard2a:
    <<: *mongod-common

    command:
      mongod
      --shardsvr
      --replSet shard2rs
      --port 27018
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - shard2a_data:/data/db

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27018",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  shard2b:
    <<: *mongod-common

    command:
      mongod
      --shardsvr
      --replSet shard2rs
      --port 27018
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - shard2b_data:/data/db

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27018",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  shard2c:
    <<: *mongod-common

    command:
      mongod
      --shardsvr
      --replSet shard2rs
      --port 27018
      --bind_ip_all
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro
      - shard2c_data:/data/db

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27018",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s


  init-shard2:
    image: mongo:8

    network_mode: "service:shard2a"

    depends_on:
      shard2a:
        condition: service_healthy
      shard2b:
        condition: service_healthy
      shard2c:
        condition: service_healthy

    volumes:
      - bootstrap_state:/bootstrap

    entrypoint:
      - /bin/sh
      - -ec
      - |
        if [ -f /bootstrap/shard2rs.done ]; then
          echo "shard2rs already initialized"
          exit 0
        fi

        echo "Initializing shard2rs..."

        mongosh \
          --quiet \
          --host 127.0.0.1 \
          --port 27018 \
          --eval '
            try {
              rs.status();
              print("shard2rs already exists");
            } catch (e) {
              if (e.codeName !== "NotYetInitialized") {
                throw e;
              }

              printjson(
                rs.initiate({
                  _id: "shard2rs",
                  members: [
                    {
                      _id: 0,
                      host: "shard2a:27018"
                    },
                    {
                      _id: 1,
                      host: "shard2b:27018"
                    },
                    {
                      _id: 2,
                      host: "shard2c:27018"
                    }
                  ]
                })
              );
            }

            while (true) {
              try {
                const s = rs.status();

                if (
                  s.members &&
                  s.members.some(
                    m => m.stateStr === "PRIMARY"
                  )
                ) {
                  print("shard2rs PRIMARY ready");
                  break;
                }
              } catch (e) {}

              sleep(1000);
            }
          '

        touch /bootstrap/shard2rs.done

        echo "shard2rs initialized"

    restart: "no"


  # ============================================================
  # MONGOS 1
  # ============================================================

  mongos1:
    image: mongo:8

    restart: unless-stopped

    networks:
      - mongo-cluster

    command:
      mongos
      --configdb configrs/configsvr1:27019,configsvr2:27019,configsvr3:27019
      --bind_ip_all
      --port 27017
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro

    ports:
      - "127.0.0.1:27017:27017"

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27017",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s

    depends_on:
      init-configrs:
        condition: service_completed_successfully

      init-shard1:
        condition: service_completed_successfully

      init-shard2:
        condition: service_completed_successfully


  # ============================================================
  # MONGOS 2
  # ============================================================

  mongos2:
    image: mongo:8

    restart: unless-stopped

    networks:
      - mongo-cluster

    command:
      mongos
      --configdb configrs/configsvr1:27019,configsvr2:27019,configsvr3:27019
      --bind_ip_all
      --port 27017
      --keyFile /etc/mongo-keyfile-dir/mongo-keyfile

    volumes:
      - mongo_keyfile:/etc/mongo-keyfile-dir:ro

    ports:
      - "127.0.0.1:27018:27017"

    healthcheck:
      test:
        [
          "CMD",
          "mongosh",
          "--quiet",
          "--host", "127.0.0.1",
          "--port", "27017",
          "--eval", "db.adminCommand({ping:1}).ok"
        ]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 10s

    depends_on:
      mongos1:
        condition: service_healthy


  # ============================================================
  # FINAL CLUSTER INITIALIZATION
  #
  # addShard + create admin
  # ============================================================

  init-cluster:
    image: mongo:8

    network_mode: "service:mongos1"

    environment:
      MONGO_ADMIN_USER: ${MONGO_ADMIN_USER:-admin}
      MONGO_ADMIN_PASSWORD: ${MONGO_ADMIN_PASSWORD:-admin}

    volumes:
      - bootstrap_state:/bootstrap

    depends_on:
      mongos1:
        condition: service_healthy

      mongos2:
        condition: service_healthy

    entrypoint:
      - /bin/sh
      - -ec
      - |
        if [ -f /bootstrap/cluster.done ]; then
          echo "cluster already initialized"
          exit 0
        fi

        echo "Adding shard1..."

        mongosh \
          --quiet \
          --host 127.0.0.1 \
          --port 27017 \
          --eval '
            const result = db.adminCommand({
              addShard:
                "shard1rs/shard1a:27018,shard1b:27018,shard1c:27018",
              name: "shard1"
            });

            printjson(result);

            if (!result.ok) {
              quit(1);
            }
          '

        echo "Adding shard2..."

        mongosh \
          --quiet \
          --host 127.0.0.1 \
          --port 27017 \
          --eval '
            const result = db.adminCommand({
              addShard:
                "shard2rs/shard2a:27018,shard2b:27018,shard2c:27018",
              name: "shard2"
            });

            printjson(result);

            if (!result.ok) {
              quit(1);
            }
          '

        echo "Creating cluster administrator..."

        mongosh \
          --quiet \
          --host 127.0.0.1 \
          --port 27017 \
          --eval '
            const admin = db.getSiblingDB("admin");

            admin.createUser({
              user: process.env.MONGO_ADMIN_USER,
              pwd: process.env.MONGO_ADMIN_PASSWORD,
              roles: [
                {
                  role: "root",
                  db: "admin"
                }
              ]
            });

            print("admin user created");
          '

        touch /bootstrap/cluster.done

        echo "MongoDB cluster initialized successfully"

    restart: "no"


# ============================================================
# NETWORK
# ============================================================

networks:
  mongo-cluster:
    driver: bridge


# ============================================================
# VOLUMES
# ============================================================

volumes:

  mongo_keyfile:

  bootstrap_state:

  configsvr1_data:
  configsvr2_data:
  configsvr3_data:

  shard1a_data:
  shard1b_data:
  shard1c_data:

  shard2a_data:
  shard2b_data:
  shard2c_data:
```
