---
title: "20. Docker Compose"
aliases:
  - "Compose Services"
tags:
  - docker
  - docker-compose
---

# 20. Docker Compose

**Docker Compose** describes a group of Docker resources in one file. Trace a two-service project from its YAML definitions to the processes that the runtime starts.

## Two services in compose.yaml

```yaml
services:
  web:
    image: nginx
  db:
    image: postgres
```

The service names are `web` and `db`. Their images are `nginx` and `postgres`. This minimal example illustrates the structure. A fresh PostgreSQL database also needs initialization settings such as a password before it can start successfully.

## From services to processes

```text
compose.yaml → docker compose → Docker API → dockerd
                                               ↓
                                           containerd
                                               ↓
                                              shim
                                               ↓
                                              runc
```

Compose translates the project into Docker Engine API operations. These create the requested networks, volumes and containers, configure port mappings and start services. The usual [[00_Docker_Index|Docker runtime path]] handles namespaces and control groups. By the time `runc` receives its configuration, it only needs to start a container process. The service abstraction belongs to Compose.

## Practice

Save the example as `compose.yaml` in an empty project directory. List the services without starting containers.

```bash
docker compose config --services
```

**Check.** The output lists `web` and `db`, one per line. These are the keys under `services` in the file.

---

[[00_Docker_Index|Course index]] · [[19_Docker_Container_Init|← 19. docker-init and Tini]] · [[21_Docker_Host_Directories|21. Docker Host Directories →]]
