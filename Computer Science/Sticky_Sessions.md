---
title: "Sticky Sessions"
aliases:
  - "Session Affinity"
  - "Session Persistence"
  - "Affinity Routing"
tags:
  - networking
  - load-balancing
  - backend
  - architecture
  - nginx
  - haproxy
  - kubernetes
---

# Sticky Sessions

**Session affinity** (also called a **sticky session**) is a routing policy that sends a client's subsequent requests to the same backend while the binding is valid and the server remains available.

It matters when a backend keeps session data in its own memory. A user can sign in successfully on one server and appear signed out on the next.

## Why the next request can fail

Suppose a load balancer distributes requests across three servers. After sign-in, only Backend 1 knows that session `abc123` belongs to user `42`.

```mermaid
flowchart LR
    C[Browser] --> LB[Load balancer]
    LB --> B1["Backend 1 · abc123 → user 42"]
    LB --> B2["Backend 2 · no matching session"]
    LB --> B3["Backend 3 · no matching session"]
```

If `GET /orders` reaches Backend 2, the browser can send a valid session ID and still receive a sign-in prompt. The same problem affects shopping carts and unfinished forms stored only on Backend 1.

## How cookie-based affinity works

On the first request, the load balancer picks a backend using its usual policy, such as round robin, weighted round robin, least connections, or random selection. It then adds a **sticky cookie** to the response.

```mermaid
sequenceDiagram
    participant C as Browser
    participant LB as Load balancer
    participant B as Backend 1
    C->>LB: POST /login
    LB->>B: POST /login
    B-->>LB: Set-Cookie: session_id=abc123
    LB-->>C: Forward session cookie and set SERVERID=backend1
    C->>LB: GET /orders with both cookies
    LB->>B: GET /orders with session_id=abc123
    B-->>LB: Orders for user 42
    LB-->>C: Orders for user 42
```

The two cookies serve different purposes.

| Cookie | Who reads it? | Decision |
| --- | --- | --- |
| `SERVERID=backend1` | Load balancer | Which server should receive the request? |
| `session_id=abc123` | Application | Which session does this request belong to? |

A routing cookie might look like this.

```http
Set-Cookie: SERVERID=backend1; Path=/; HttpOnly; Secure; SameSite=Lax
```

The application still validates the session. Selecting Backend 1 grants no access to user 42's orders.

## Choosing a routing key

| Key | Useful when | Main limitation |
| --- | --- | --- |
| Cookie | Browsers can retain a server assignment across requests and IP changes. | The client must accept and return the cookie. Its lifetime can differ from the application session's lifetime. |
| Source IP | A transport-layer load balancer needs affinity without HTTP cookies. | A shared proxy or network address translation (NAT) can send an entire office to one server. Mobile clients may change IP addresses. |
| HTTP header | An API gateway or service mesh has a stable user or tenant ID. | A trusted component must verify or set the header. Large tenants can overload one backend. |

A balancer can also **hash** a key to select a server. Consistent hashing limits how many keys move when servers join or leave the pool. Routing by URL path alone groups requests by resource and gives no guarantee that one user's requests across different paths stay together.

## What happens when a server fails?

If Backend 1 fails, the balancer may route the next request to Backend 2. Backend 2 can accept traffic, but it cannot recover a session stored only in Backend 1's memory. Long-lived bindings can also leave new servers idle while existing servers stay busy.

**Affinity controls routing. It does not replicate session data.**

With a shared session store, every backend can look up `abc123` in Redis or a database.

```mermaid
flowchart LR
    C[Browser] --> LB[Load balancer]
    LB --> B1[Backend 1]
    LB --> B2[Backend 2]
    LB --> B3[Backend 3]
    B1 --> S[(Shared session store)]
    B2 --> S
    B3 --> S
```

The application instances can now handle requests interchangeably. Another option is a client-held JSON Web Token (JWT) that every backend can validate, provided the request needs no other server-local state.

Use affinity when an application depends on local state and can tolerate losing it. If sessions must survive deployments or server failures, make that state available to every backend.

## Sources

- [NGINX upstream routing and hashing](https://nginx.org/en/docs/http/ngx_http_upstream_module.html)
- [AWS Application Load Balancer — Sticky sessions](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-target-group-attributes.html#sticky-sessions)
