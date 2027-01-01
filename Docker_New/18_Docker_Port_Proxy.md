---
title: "18. Published Ports and docker-proxy"
aliases:
  - "docker-proxy"
tags:
  - docker
  - networking
---

# 18. Published Ports and docker-proxy

**`docker-proxy`** is an optional userspace helper for published ports. Check whether it participates in a particular port mapping on your Linux host.

## Where the proxy fits

The main runtime path starts the container process.

```text
dockerd → containerd → shim → runc
```

[[17_Docker_Networking|Docker networking]] handles port publishing separately. Depending on host configuration, kernel forwarding rules can handle a connection without a separate proxy process.

## Practice

Reuse the Nginx container from the networking lesson or start it with the following command. The port can be reachable on all host interfaces, so use `-p 127.0.0.1:8080:80` for a local test.

```bash
docker run -p 8080:80 nginx
```

From another host terminal, check the process list.

```bash
ps -ef | grep '[d]ocker-proxy'
```

**Check.** Look for arguments identifying host port `8080` and container port `80`. If the page loads at `http://127.0.0.1:8080` without a matching process, the mapping works without a visible `docker-proxy` for that port.

---

[[00_Docker_Index|Course index]] · [[17_Docker_Networking|← 17. Docker Networking]] · [[19_Docker_Container_Init|19. docker-init and Tini →]]
