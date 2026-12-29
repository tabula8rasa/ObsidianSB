---
title: "Web Application Caching"
aliases:
  - "Caching in Web Applications"
  - "Cache в Веб-приложении"
tags:
  - caching
  - web
  - performance
  - redis
---

# Web Application Caching

A **cache** keeps a reusable copy of data close to where it is needed. Reusing a product page can save a network round trip, a database query, or both. During traffic spikes, those savings reduce latency, server load, and cost.

## Five places to cache data

A product page can use several layers. Each cache hit skips the work behind that layer.

**In-process memory.** A Python dictionary gives fast access to configuration, feature flags, and lookup tables without network calls or serialization. Each replica uses its own memory, can drift out of sync, and loses its copy on restart.

> [!example]- In-process cache
> ![[Pasted image 20260325161138.png]]

**Shared cache.** With **cache-aside**, the application checks Redis first. On a miss, it reads the database, stores the result in Redis, and returns it. Replicas share entries at the cost of a network hop and another service to operate. Monitor memory, eviction, and stale data. Redis also supports lists, sets, hashes, and counters for uses such as sessions and rate limiting.

> [!example]- Redis and the database
> ![[Pasted image 20260325161154.png]]

**Reverse proxy.** Nginx can serve repeated public `GET` requests for pages, static files, and API responses without calling the application, Redis, or the database.

> [!example]- Reverse proxy cache
> ![[Pasted image 20260325161343.png]]

**Content delivery network (CDN).** Edge servers near users serve images, scripts, stylesheets, fonts, videos, and public API responses. Cached copies reduce origin traffic and can keep content available during an outage.

> [!example]- CDN edge servers
> ![[Pasted image 20260325161353.png]]

**Browser cache.** A fresh response in memory or on disk can eliminate the network request entirely. A public catalog can set different freshness limits for browsers and shared caches.

```http
Cache-Control: public, max-age=60, s-maxage=300
```

The browser treats the response as fresh until its age reaches 60 seconds. Shared caches use 300 seconds. Use `private` to restrict storage to private caches. Once stale, a browser can revalidate using `ETag` or `Last-Modified`. A `304 Not Modified` response lets it reuse the body.

## Managing entries

| Decision | Practical rule |
| --- | --- |
| **Key** | Use a structure like `prod:billing:user:42:v3` to separate environments, group keys, and migrate formats. Include every input that changes the result, such as user, role, language, currency, region, or device. |
| **Time to live (TTL)** | Choose how long stale data is tolerable. Use long lifetimes for versioned assets and reference data, shorter ones for feeds and sessions. Short lifetimes increase misses. |
| **Invalidation** | After a database commit, delete or refresh the affected keys, publish a change through Kafka or RabbitMQ, or switch to a new key version. Check every layer that holds a copy. |
| **Eviction** | Under memory pressure, remove the least recently used (LRU) or least frequently used (LFU) entries. Other policies select random keys or those closest to expiry. |

## Avoiding bursts of work

A **cache stampede** occurs when many requests miss the same popular key and rebuild it simultaneously. Let one request refresh the key under a lock, serve stale data during refresh when allowed (`stale-while-revalidate`), or prewarm the entry. Randomizing TTLs (**jitter**) spreads expirations across different keys.

**Prefetching** starts work before the next request. The source video illustrates this with a Google sign-in example where the server prepares data after email entry while the user types a password.

For editor drafts and unfinished forms, `localStorage` can preserve state across tab closures without a backend call. Browser storage has limits, can be cleared, and may go stale. Keep secrets out of it and treat the server as authoritative.

## What is worth caching?

Cache repeated reads, stable catalog data, media, and expensive aggregates. Skip one-off results and objects whose storage cost exceeds the work saved. For rapidly changing data, consider how reliably you can invalidate every copy.

> [!warning] A stale result can change a decision.
> Verify balances, trades, permissions, and one-time token use against authoritative state. Keep personalized responses out of shared caches unless users are reliably isolated.

Check performance on a cache miss. A high hit rate can hide missing indexes, slow SQL, expensive business logic, or a poor service design.

## Sources

- [Source video on web application caching](https://www.youtube.com/watch?v=XhBNdlvXj2U)
