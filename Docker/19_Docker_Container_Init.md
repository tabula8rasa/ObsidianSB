---
title: "19. docker-init and Tini"
aliases:
  - "Docker Init Process"
tags:
  - docker
  - linux
---

# 19. docker-init and Tini

The process with ID (PID) **1** in a Linux [[14_Docker_Linux_Namespaces|PID namespace]] has special responsibilities. Use a small init process when an application handles termination signals poorly or leaves exited children behind.

## What changes with --init

```bash
docker run --init myimage
```

```text
PID 1  docker-init (Tini)
           ↓
       application
```

The init process forwards signals to the application. It can adopt orphaned descendants and collect the exit status of terminated children, removing their zombie entries from the process table.

Without `--init`, Python, Nginx or Bash can run directly as PID 1. A program that handles signals and reaps its children can perform this role itself.

## Practice

Compare the command name of PID 1 in two short-lived BusyBox containers.

```bash
docker run --rm busybox cat /proc/1/comm
docker run --rm --init busybox cat /proc/1/comm
```

**Check.** The first command normally prints `cat`. The second shows the configured init program, typically `docker-init`, with `cat` running as its child.

---

[[00_Docker_Index|Course index]] · [[18_Docker_Port_Proxy|← 18. Published Ports and docker-proxy]] · [[20_Docker_Compose|20. Docker Compose →]]
