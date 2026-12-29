---
title: CAP and PACELC
aliases:
  - CAP Theorem
  - PACELC
tags:
  - distributed-systems
  - cap
  - pacelc
---

# CAP and PACELC

## CAP during a network partition

The **CAP theorem** says that when replicas lose contact, a distributed system cannot guarantee both consistency and availability.

- **C — Consistency.** A read sees the latest completed write, assuming no concurrent writes.
- **A — Availability.** Every request to a functioning node eventually succeeds.
- **P — Partition tolerance.** The system can operate despite lost communication between nodes.

Suppose one replica accepts a new price while another is unreachable. What happens when a client reads from the isolated replica?

- **CP** — Block or reject the read to avoid returning a stale price.
- **AP** — Answer immediately with the local price, which may be stale.

![[Pasted image 20260324143847.png]]

## PACELC during normal operation

**PACELC** adds a second trade-off.

- **If partitioned (P)**, choose between **availability (A)** and **consistency (C)**.
- **Else (E)**, choose between **lower latency (L)** and **stronger consistency (C)**.

Even on a healthy network, waiting for other replicas to confirm a price update takes time. A local read can be faster but may miss a recent update.

![[Pasted image 20260324204844.png]]
