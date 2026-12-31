---
title: NTP Servers
aliases:
  - Network Time Protocol
tags:
  - networking
  - ntp
  - time-sync
  - distributed-systems
---

# NTP Servers

**Network Time Protocol (NTP) servers** give machines on a network a shared time reference. Each machine keeps its own clock, and those clocks run at slightly different rates. Even if they start in sync, they gradually drift apart.

## Why clock drift matters

- **Logs and monitoring.** If two servers disagree about the time, a response can appear in the logs before the request that triggered it.
- **Authentication.** A server whose clock runs ahead may reject a valid token as expired.
- **Scheduled work.** Machines can disagree about when a shared deadline has passed.

## How time reaches each machine

```text
Reference clock
      ↓
Primary NTP server    (stratum 1)
      ↓
Internal NTP server   (stratum 2)
      ↓
Application servers and other devices
```

**Stratum** describes a server's position in the synchronization hierarchy. A primary server reads a reference clock directly. A secondary server synchronizes over the network and can supply time to other machines. A lower stratum alone does not guarantee better accuracy.

The diagram shows one path. In practice, organizations can run several internal NTP servers that consult independent upstream sources. This reduces external traffic, helps detect faulty sources, and keeps synchronization available if one server fails.

## How clients stay in sync

An NTP client periodically exchanges timestamps with a server to estimate the network round-trip **delay** and the difference between their clocks, called the **offset**. The client uses repeated measurements to correct its system clock and compensate for drift.

NTP keeps clocks close to Coordinated Universal Time (UTC). Each operating system applies its own time zone for display.

> [!important] Synchronized clocks still have a margin of error.
> Two events on different machines can occur closer together than that margin. Their timestamps alone cannot establish which happened first.

## Sources

- [RFC 5905 — Network Time Protocol Version 4](https://www.rfc-editor.org/rfc/rfc5905)
- [RFC 8633 — Network Time Protocol Best Current Practices](https://www.rfc-editor.org/rfc/rfc8633)
