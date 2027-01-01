---
title: "HTTP Request Methods"
aliases:
  - "HTTP Methods"
  - "HTTP Verbs"
tags:
  - programming
  - backend
  - http
  - rest
  - api
---

# HTTP Request Methods

An **HTTP method** tells the server what the client wants to do with the target resource. In the request below, `GET` asks for a representation of `/api/telegram`. The final token identifies the protocol version.

```http
GET /api/telegram HTTP/1.1
Host: example.com
```

The shorter examples below omit the version, host and message framing to focus on method semantics.

## Three questions to ask before sending a request

1. **Is it safe?** The client asks only to read data. A server can log a `GET` or increment a metric. A link that deletes a user on `GET` violates this contract, and a crawler could follow it.
2. **Is it idempotent?** Repeating an identical request has the same intended effect on the server as sending it once. A second `DELETE /users/10` may return a different status. The user is still absent.
3. **Is the response cacheable?** A cache needs permission under the method's rules and the response's caching policy. Most HTTP caches handle `GET` and `HEAD`. Some other methods allow caching under specific conditions. Even a successful `GET` can carry `Cache-Control: no-store`.

## Method comparison

“No” under idempotence means the method makes no general guarantee. A particular operation may still be safe to repeat.

| Method | Intended effect | Safe | Idempotent | Typical use in a REST API |
| --- | --- | --- | --- | --- |
| `GET` | Retrieve a representation | Yes | Yes | Read a record or collection |
| `HEAD` | Retrieve response metadata | Yes | Yes | Inspect a file |
| `POST` | Ask the target to process input | No | No | Create an order or trigger an action |
| `PUT` | Create or replace at a known address | No | Yes | Replace a record |
| `PATCH` | Apply a set of changes | No | No | Update selected fields |
| `DELETE` | Remove the target's current association with a resource | No | Yes | Delete a record |
| `OPTIONS` | Discover communication options | Yes | Yes | Browser preflight |
| `TRACE` | Echo a request for diagnostics | Yes | Yes | Often disabled |
| `CONNECT` | Establish a tunnel | No | No | Usually handled by a proxy client |
| `PURGE` | Invalidate cached copies | No | Implementation-specific | Cache administration |
| `QUERY` | Run a read-only query with a body | Yes | Yes | Complex searches where supported |

## Reading data

### GET

Use `GET` for a page, a profile, a product or a filtered collection. Put ordinary filters in the URL. A request body has no generally defined meaning for `GET`, and some intermediaries reject it.

```http
GET /users
GET /users/15
GET /products?category=laptop
GET /api/users/15
```

The last request selects user `15` under the API's path prefix. Changing the path selects another target. Changing the method changes the operation.

### HEAD

Use `HEAD /files/report.pdf` to check availability, type, size or modification time before downloading a file. A possible response is shown below.

```http
HTTP/1.1 200 OK
Content-Type: application/pdf
Content-Length: 245000
Last-Modified: Tue, 10 Jun 2026 12:00:00 GMT
```

The response ends after the headers. When present, `Content-Length` describes the number of bytes the corresponding `GET` would have returned. A server may omit fields that it would have to generate the body to compute. See [[05_HTTP_Message_Framing|how receivers find the end of a message]].

### QUERY

Use `QUERY` when a read-only search needs structured input that would be awkward or too long in a URL.

```http
QUERY /api/products/search
Content-Type: application/json

{
  "category": "laptop",
  "price": {
    "min": 50000,
    "max": 120000
  },
  "brands": ["Lenovo", "Asus", "HP"]
}
```

[RFC 10008](https://www.rfc-editor.org/rfc/rfc10008.html) defines `QUERY` as safe and idempotent. Check support across the client, gateway, proxies and framework. If the API exposes only a `POST` search endpoint, use it according to its contract. A generic client cannot infer read-only behavior from `POST` alone.

## Creating, replacing and deleting data

### POST

Send input to a collection or action endpoint. Common examples include submitting a form, creating a user, placing an order, starting a payment and sending a message.

```http
POST /api/users
Content-Type: application/json

{
  "name": "Ivan",
  "email": "ivan@example.com"
}
```

Suppose the server creates user `15` and the response is lost. A second request may create another user. The same problem with `POST /api/orders` can produce two orders. Before retrying, check whether the API supports deduplication, for example through an idempotency key.

### PUT

Send the desired replacement to the known target. Depending on the API, this can also create the resource if it is absent.

```http
PUT /api/users/15
Content-Type: application/json

{
  "name": "Ivan Petrov",
  "email": "ivan.petrov@example.com"
}
```

Here the name and email form the complete writable state. Repeating the request leaves the same values in place. Check the API's rules for omitted fields before sending an incomplete replacement.

### PATCH

Send instructions for changing the target. This API interprets a JSON object as a set of fields to assign.

```http
PATCH /api/users/15
Content-Type: application/json

{
  "email": "new-email@example.com"
}
```

The name stays `Ivan Petrov`. Assigning the same email twice gives the same result. Another API might accept this operation on a balance.

```json
{
  "operation": "increase_balance",
  "amount": 100
}
```

Starting from `500`, one application gives `600` and two give `700`. The patch format and operation determine whether repetition is safe. [RFC 5789](https://www.rfc-editor.org/rfc/rfc5789.html#section-2) defines no universal JSON patch format.

### DELETE

```http
DELETE /api/users/15
DELETE /api/files/100
```

If the first request removes user `15`, a retry can return `404 Not Found` or `204 No Content` according to the API. Likewise, deleting file `100` twice leaves it absent. **Idempotence concerns the intended effect, even when the responses differ.**

## Discovery, diagnostics and proxies

### OPTIONS

A request such as `OPTIONS /api/users` can return the methods supported by the target.

```http
HTTP/1.1 204 No Content
Allow: GET, POST, OPTIONS
```

Browsers also use `OPTIONS` for a Cross-Origin Resource Sharing (CORS) preflight. The browser checks the relevant `Access-Control-Allow-*` fields. The `Allow` header alone grants no cross-origin permission.

### TRACE

`TRACE /api/telegram` asks the recipient to reflect the request so that the client can inspect changes made by intermediaries. Many deployments disable it because reflected fields can expose sensitive information, a concern associated with cross-site tracing. Never include credentials or cookies in a trace request.

### CONNECT

An HTTP proxy can open a TCP tunnel to an HTTPS destination.

```http
CONNECT example.com:443 HTTP/1.1
Host: example.com:443
```

After a successful response the client can negotiate TLS with the destination through the tunnel. The proxy client usually handles this step before the application sends its ordinary API request.

### PURGE

`PURGE /images/logo.png` can invalidate a cached copy in a reverse proxy such as Varnish or a content delivery network (CDN). The origin file remains available. This extension depends on the cache configuration. Other systems expose an administrative endpoint such as `POST /api/cache/purge`.

## Choosing a method

Create, read, update and delete (CRUD) operations often map to HTTP methods as follows. Representational State Transfer (REST) APIs can also expose actions that fall outside this mapping.

| Operation | Example |
| --- | --- |
| Create in a collection | `POST /users` |
| Read | `GET /users/15` |
| Replace | `PUT /users/15` |
| Modify selected fields | `PATCH /users/15` |
| Delete | `DELETE /users/15` |

```mermaid
flowchart TD
    A{What does the client need?} -->|Read| B{Metadata only?}
    B -->|Yes| C[HEAD]
    B -->|No| D{Structured request body?}
    D -->|No| E[GET]
    D -->|Yes| F[QUERY if supported, otherwise a documented POST search]
    A -->|Write| G{What should change?}
    G -->|Create in a collection or run an action| H[POST]
    G -->|Set the full state at a known URL| I[PUT]
    G -->|Apply changes| J[PATCH]
    G -->|Remove the target| K[DELETE]
    A -->|Infrastructure| L[See OPTIONS, TRACE, CONNECT and PURGE]
```

For retry decisions, use the [IANA method registry](https://www.iana.org/assignments/http-methods/) and [HTTP method semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-9) together with the endpoint's documented behavior.

---

[[00_HTTP_Index|Course index]] · [[HTTP_Interview_Questions|Interview questions →]]
