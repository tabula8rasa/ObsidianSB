---
title: "17. Docker Networking"
aliases:
  - "Docker Bridge Networking"
tags:
  - docker
  - networking
---

# 17. Docker Networking

Trace traffic from a container's **network namespace** to the host on a Linux bridge network. Docker connects the namespace to other networks using Linux networking mechanisms.

![[Pasted image 20260815005542.png]]

## From eth0 to the host

```text
container NET namespace
        │
       eth0
        │
      veth pair
        │
host-side veth
        │
   Linux bridge
        │
    host network
        │
     Internet
```

1. A [[14_Docker_Linux_Namespaces|network namespace]] has its own network stack, interfaces, IP addresses, routes and sockets. A fresh namespace alone has no connection to the host network.
2. A virtual Ethernet (`veth`) pair connects the two sides. Packets sent into `eth0` in the container arrive at its host-side peer and vice versa.
3. A Linux bridge joins the host-side interfaces of multiple containers. Host routing, forwarding rules and outbound network address translation (NAT) can then carry traffic to external networks.

## Publishing a port

```bash
docker run -p 8080:80 nginx
```

Docker maps host port `8080` to container port `80`. This example can expose the service on all host interfaces. For a local test, use `-p 127.0.0.1:8080:80`.

The runtime `runc` can create or join a network namespace. Docker's networking layer handles the Ethernet pair, bridge, addresses, routes, NAT, firewall rules and port publishing. The [[18_Docker_Port_Proxy|userland proxy]] can also participate, depending on the configuration.

## Practice

With the example running, use another terminal on the Linux host.

```bash
docker network ls
docker network inspect bridge
ip link
ip addr
ip route
```

**Check.** Locate the container address in the bridge inspection output. Find the corresponding subnet in the host routes and the bridge and virtual Ethernet interfaces in the link list. Visit `http://127.0.0.1:8080` on the host to check the port mapping.

---

[[00_Docker_Index|Course index]] · [[16_Docker_Linux_Kernel_Primitives|← 16. Linux Kernel Primitives Behind Docker]] · [[18_Docker_Port_Proxy|18. Published Ports and docker-proxy →]]
