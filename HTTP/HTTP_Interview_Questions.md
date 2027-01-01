---
title: "HTTP Interview Questions"
aliases:
  - "HTTP Interview Cheat Sheet"
tags:
  - http
  - api
  - interview
---

# HTTP Interview Questions

Practice explaining what a client sends, how the server responds, and what the client can do next. The examples show only the parts of each HTTP exchange relevant to the question.

1. [[#When should a server return 401 or 403?]]
2. [[#When should I use POST, PUT, or PATCH?]]
3. [[#How do cookies differ from other HTTP headers?]]
4. [[#How do cookie attributes protect a session?]]
5. [[#What does CORS allow?]]
6. [[#Which attacks affect web applications?]]
7. [[#How does HTTP signal a rate limit?]]
8. [[#How do I transfer files over HTTP?]]
9. [[#How does HTTP caching work?]]
10. [[#When should a server return 200, 201, or 204?]]

[[#Quick reference]]

## When should a server return 401 or 403?

**401 Unauthorized** means the request lacks valid authentication credentials for the resource. **403 Forbidden** means the server understood the request and refuses to fulfill it. Insufficient permissions are a common reason for a `403`, but the status alone does not prove the server knows the caller’s identity.

Consider an application programming interface (API) that protects `GET /admin`.

| Credentials | Result | Next step |
| --- | --- | --- |
| Missing token | `401 Unauthorized` | Authenticate and supply a token. |
| Valid token with role `USER` | `403 Forbidden` | Check permissions. Repeating the request with the same token is unlikely to help. |
| Valid administrator token | `200 OK` | Use the response. |

### Authentication challenges

A client requests a protected profile without credentials.

```http
GET /api/profile HTTP/1.1
Host: example.com
```

The server identifies an authentication scheme the client can use.

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer
```

A [401 response must include a challenge](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.2) in `WWW-Authenticate`. A server using Basic authentication might send `WWW-Authenticate: Basic realm="admin"` instead.

A missing, expired, or malformed access token, an invalid JSON Web Token (JWT) signature, a missing or invalid session, or incorrect credentials can all lead to `401`. A bearer-token client typically refreshes its token or asks the user to sign in again.

### Access decisions

A user with role `USER` may be able to read their own profile but receive `403 Forbidden` for `GET /admin/users`. A server that wants to conceal a resource’s existence may return `404 Not Found` instead.

## When should I use POST, PUT, or PATCH?

Choose the method by the meaning of the request body. **Idempotence** means repeating the same request has the same intended effect on the server as sending it once. The responses can differ.

| Method | What the body describes | Idempotent by definition? |
| --- | --- | --- |
| `POST` | Data for the target to process, often to create a resource or start an action | No |
| `PUT` | The desired replacement state at a known target | Yes |
| `PATCH` | A set of changes to apply to the target | No, it depends on the changes |

### POST and retries

The server defines how to process the submitted data. A collection can create a user and assign a new uniform resource identifier (URI).

```http
POST /users
Content-Type: application/json

{"name": "Alice"}
```

The response identifies the new resource.

```http
HTTP/1.1 201 Created
Location: /users/123
```

Other endpoints can start actions, such as `POST /payments/123/refund` or `POST /reports/generate`.

If a client times out after `POST /payments`, the payment may already exist. A retry could create a second payment. If the API supports deduplication, send the same key with the original request and every retry of that operation.

```http
Idempotency-Key: 8c4a...
```

### PUT and omitted fields

Use `PUT` to create or replace the state at a known URI. Suppose this request sets the current state of user `123`.

```http
PUT /users/123
Content-Type: application/json

{"name": "Alice", "email": "alice@example.com", "age": 25}
```

Sending the same request three times still leaves Alice with the same name, email, and age. Now send a replacement containing only the name.

```json
{"name": "Bob"}
```

If the API accepts this as a complete replacement and drops omitted fields, the stored state becomes `{"name": "Bob"}`. Other APIs may reset omitted fields to defaults or reject an incomplete representation.

### PATCH and patch formats

Start again with Alice’s full record. This API interprets the following request as a change to `name` alone, leaving `email` and `age` intact.

```http
PATCH /users/123
Content-Type: application/json

{"name": "Bob"}
```

The patch format determines the meaning of the body. **JSON Merge Patch** (`application/merge-patch+json`) uses the same object, `{"name": "Bob"}`. **JSON Patch** (`application/json-patch+json`) expresses the edit as a list of operations.

```json
[
  {"op": "replace", "path": "/name", "value": "Bob"}
]
```

Setting the name to Bob repeatedly has the same intended effect as setting it once. Appending an item to an array repeatedly can create duplicates. See [[HTTP_Request_Methods|HTTP request methods]] for more on method semantics.

## How do cookies differ from other HTTP headers?

**A cookie is state the browser manages through HTTP headers.** A server sends `Set-Cookie` in a response.

```http
HTTP/1.1 200 OK
Set-Cookie: session_id=abc123; HttpOnly; Secure; SameSite=Lax
```

If the browser accepts the cookie, it stores the value and attributes. On a matching request, it automatically adds the name and value.

```http
Cookie: session_id=abc123
```

The browser checks the host or `Domain`, `Path`, `Secure`, `SameSite`, and expiration (`Expires` or `Max-Age`). For example, `Set-Cookie: session=123; Path=/admin` matches `/admin/users` and excludes `/api/profile`.

### Cookies and bearer tokens

Application code often sets a bearer token explicitly.

```http
Authorization: Bearer <token>
```

Depending on the client and authentication design, a token can live in memory, `sessionStorage`, `localStorage`, a platform’s secure storage, or an `HttpOnly` cookie. Page scripts can read `localStorage`, so cross-site scripting (XSS) can expose tokens stored there. With an `HttpOnly` cookie, the browser sends the cookie itself. Page scripts cannot extract its value to build an `Authorization` header.

## How do cookie attributes protect a session?

Each attribute addresses a different risk. A session cookie can combine all three.

| Example | Effect |
| --- | --- |
| `Set-Cookie: session=abc; Secure` | The browser can send it to `https://example.com` and withholds it from `http://example.com`. |
| `Set-Cookie: session=abc; HttpOnly` | Page scripts cannot read it through `document.cookie`. Scripts can still trigger authenticated requests. |
| `Set-Cookie: session=abc; SameSite=Lax` | The browser considers the site that initiated the request and the type of navigation. |

### Choosing SameSite

- **`SameSite=Strict`** restricts the cookie to same-site requests. Even following a link from another site can leave the first request without the session cookie.
- **`SameSite=Lax`** also allows cross-site top-level navigation with a safe method. Following a link with `GET` can qualify. A cross-site `GET` for an embedded image does not.
- **`SameSite=None; Secure`** permits cross-site use, subject to browser privacy settings. Modern browsers require `Secure` with `None`.

Limit the cookie’s scope and lifetime using `Domain`, `Path`, and `Max-Age` or `Expires`. Omit `Domain` to restrict it to the issuing host. See [MDN’s Set-Cookie reference](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

## What does CORS allow?

**Cross-Origin Resource Sharing (CORS)** lets a server tell a browser when JavaScript from another origin may read a response. By default, the browser’s same-origin policy restricts such reads.

An **origin** combines scheme, host, and port. The hosts in `https://example.com:443` and `https://api.example.com:443` differ, so these URLs have different origins. They are still same-site for cookie purposes.

Suppose a page at `https://frontend.example.com` requests `https://api.example.com/users`. The API can grant that origin access to the response.

```http
Access-Control-Allow-Origin: https://frontend.example.com
```

### Preflight

Before sending a cross-origin `PATCH` with an `Authorization` header, the browser can check permission with an `OPTIONS` request.

```http
OPTIONS /users
Origin: https://frontend.example.com
Access-Control-Request-Method: PATCH
Access-Control-Request-Headers: Authorization
```

The API allows the requested origin, method, and header.

```http
Access-Control-Allow-Origin: https://frontend.example.com
Access-Control-Allow-Methods: GET, POST, PATCH
Access-Control-Allow-Headers: Authorization
```

After a successful preflight, the browser sends the `PATCH`. The actual response still needs the appropriate CORS headers for the script to read it.

### Credentials and enforcement

For a cross-origin fetch with `credentials: "include"`, the response must name the allowed origin explicitly and allow credentials.

```http
Access-Control-Allow-Origin: https://frontend.example.com
Access-Control-Allow-Credentials: true
```

The wildcard `*` cannot replace the explicit origin here. Cookie policies still apply.

> [!warning] A blocked read can follow a successful request
> Some requests reach the server without a preflight. The browser may hide the response from JavaScript even after the server has processed the request. Tools such as curl and Postman and server-to-server clients operate outside browser CORS enforcement. Enforce authorization on the server.

See [MDN’s CORS guide](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS).

## Which attacks affect web applications?

Common risks arise from how applications handle untrusted data, browser credentials, embedded pages, and redirects.

### Cross-site scripting and cross-site request forgery

**Cross-site scripting (XSS)** lets an attacker run JavaScript in a trusted origin. That code can read accessible tokens and page data, make requests as the user, or alter the Document Object Model (DOM) to display a phishing form.

Use context-specific output encoding, safe DOM operations, and sanitization when rendering untrusted HTML. A restrictive `Content-Security-Policy` provides another layer of protection. `HttpOnly` limits direct cookie theft while leaving other XSS risks in place. See [OWASP’s XSS prevention guide](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html).

**Cross-site request forgery (CSRF)** exploits credentials the browser attaches automatically. A user signs in, the browser stores a session cookie, and another site induces the browser to send an unwanted request. If the cookie is eligible, the server may treat the request as the user’s own.

Identify which credentials the browser sends automatically. For state-changing requests, use CSRF tokens, check `Origin` or `Referer`, and set an appropriate `SameSite` policy. See [OWASP’s CSRF prevention guide](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).

### Clickjacking

An attacker disguises a page embedded in an `<iframe>` so the user clicks a hidden control. If the page should never be framed, use this response header.

```http
Content-Security-Policy: frame-ancestors 'none'
```

The older `X-Frame-Options: DENY` header also blocks framing. See [OWASP’s clickjacking defenses](https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html).

### Open redirects

Consider a login page that redirects to whatever URL appears in a query parameter.

```text
/login?redirect=https://evil.example
```

After signing in, the user lands on an untrusted site. Validate the destination against an allowlist or accept only validated local paths. See [OWASP’s redirect validation guide](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html).

## How does HTTP signal a rate limit?

A server commonly returns **429 Too Many Requests** when the caller exceeds a quota. The optional `Retry-After` header below asks the client to wait 30 seconds before retrying.

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 30
```

### Where to count requests

Enforce a limit in the application, at an ingress controller, or through a proxy or API gateway such as Nginx, Envoy, or Kong. Choose a key that represents the quota owner. Options include the client IP address, user ID, API key, JWT subject, tenant, endpoint, or a combination.

Network address translation (NAT) can place many users behind one public IP address. A single busy user could exhaust an IP-based quota for everyone sharing it.

### How to count requests

| Algorithm | Behavior |
| --- | --- |
| Fixed window | Reset the count at each boundary. Adjacent windows can allow a burst around the boundary. |
| Sliding window | Count or estimate requests over the most recent interval. |
| Token bucket | Refill tokens at a steady rate. Saved tokens allow short bursts up to the bucket capacity. |
| Leaky bucket | In the queue model, drain requests at a controlled rate and reject overflow. |

**Local counters apply per replica.** With three independent replicas allowing 100 requests per minute each, a client reaching all three could send 300 requests in a minute. For one shared quota, coordinate counters through Redis, a gateway with shared state, or a distributed rate limiter.

## How do I transfer files over HTTP?

HTTP carries body data as bytes. Choose a media type based on how the receiver should interpret those bytes, then decide how to read and write them.

### Upload formats

Use `multipart/form-data` for a form containing a file, metadata, and other fields. The boundary separates the parts.

```http
POST /upload
Content-Type: multipart/form-data; boundary=abc
```

Use `application/octet-stream` for arbitrary binary data when the file itself is the body.

```http
PUT /files/123
Content-Type: application/octet-stream

<binary bytes>
```

If the API requires text inside JSON, Base64 can encode the bytes as a string.

```json
{"file": "SGVsbG8..."}
```

Base64 turns each group of three bytes into four characters. For large inputs that adds about **33%** before JSON and HTTP overhead.

### Streaming large uploads

**The media type does not enable streaming.** A client can buffer an entire `application/octet-stream` file in memory. To bound memory use, read a chunk, process or write it, and repeat.

```text
Read 64 KB → write 64 KB → read 64 KB → write 64 KB → …
```

Check timeouts and body size limits along the route. Use backpressure so a slow writer can slow the reader. Plan for checksum verification, retries, and resumable uploads. For very large files, a presigned URL can let the client upload directly to object storage while the application backend handles authorization.

### Resuming downloads and seeking in media

A client can request an inclusive range of byte offsets.

```http
Range: bytes=1000000-1999999
```

A server honoring this range for a sufficiently large file returns `206 Partial Content` with 1,000,000 bytes. A server that ignores the range can return the entire file with `200 OK`. Check the status before appending bytes to a partial download.

## How does HTTP caching work?

A browser, proxy, reverse proxy, or content delivery network (CDN) can store a response for reuse. Ask three questions about the response. **Who may store it? How long is it fresh? How can the cache validate it?**

### Cache-Control directives

| Response header | Effect |
| --- | --- |
| `Cache-Control: max-age=3600` | The freshness lifetime is 3,600 seconds. |
| `Cache-Control: public, max-age=3600` | A shared cache such as a CDN may store the response. Its freshness lifetime is one hour. |
| `Cache-Control: private, max-age=300` | Only a private cache such as the user’s browser may store it. The freshness lifetime is five minutes. |
| `Cache-Control: no-store` | Caches must skip storage of this response. |
| `Cache-Control: no-cache` | Caches may store the response but must validate it before reuse. |

### Revalidation

The origin can include an entity tag (`ETag`) in its response.

```http
ETag: "abc123"
```

A cache can submit that tag on a subsequent `GET`.

```http
If-None-Match: "abc123"
```

If the selected representation still matches, the server can reply without retransmitting the body.

```http
HTTP/1.1 304 Not Modified
```

The cache updates its metadata and reuses its stored body. If the representation has changed, the server normally returns `200 OK` with the current body.

A modification timestamp can also serve as a validator. The original response supplies the date.

```http
Last-Modified: Sun, 09 Aug 2026 10:00:00 GMT
```

The next request can use that date to ask whether anything changed.

```http
If-Modified-Since: Sun, 09 Aug 2026 10:00:00 GMT
```

An unchanged representation can again yield `304 Not Modified`.

### Selecting a variant at the CDN

With `Vary: Accept-Encoding`, the cache must account for the request’s `Accept-Encoding` value when choosing a stored response. A compressed variant may be unsuitable for another client requesting the same URL.

```text
Fresh hit   Client → CDN → cached response → Client
Miss        Client → CDN → Origin → CDN → Client
```

A fresh, reusable hit avoids an origin request. On a miss, the CDN can store the origin’s response if the caching rules allow it.

## When should a server return 200, 201, or 204?

All three indicate success. Choose the status by what happened and what the response carries.

### 200 OK

A successful `GET /users/123` can return the user representation.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"id": 123, "name": "Alice"}
```

A `POST`, `PUT`, or `PATCH` can also return `200` with an operation result or the updated representation.

### 201 Created

When `POST /users` creates Alice, the server can identify the new resource with `Location` and include its representation.

```http
HTTP/1.1 201 Created
Location: /users/123
Content-Type: application/json

{"id": 123, "name": "Alice"}
```

A `PUT` that creates a resource at a previously unused URI also returns `201`.

### 204 No Content

A successful `DELETE /users/123` can finish with just a status line and headers.

```http
HTTP/1.1 204 No Content
```

**A 204 response cannot contain a body.** A successful `PUT`, `PATCH`, or `POST` can use `204` when there is no content to return.

| Outcome of `DELETE /users/123` | Status |
| --- | --- |
| Deleted, no body needed | `204 No Content` |
| Deleted, result included | `200 OK` |
| Accepted for asynchronous processing, completion pending | `202 Accepted` |

## Quick reference

| Interview cue | Short answer |
| --- | --- |
| `401` / `403` | Missing or invalid credentials / request refused, often for lack of permission |
| `POST` / `PUT` / `PATCH` | Process / replace or create / apply changes. Only `PUT` guarantees idempotent semantics among these three. |
| `Cookie` | Browser sends eligible stored values according to host, path, lifetime, and request context. |
| `Secure` / `HttpOnly` / `SameSite` | Secure transport / restrict script access / restrict cross-site sending |
| CORS | Browser rules for sharing responses across origins |
| XSS / CSRF | Untrusted code in a trusted origin / unwanted request with existing credentials |
| Clickjacking / open redirect | Disguised click target / unchecked redirect destination |
| `429` / `Retry-After` | Quota exceeded / suggested wait |
| `multipart/form-data` / `application/octet-stream` / Base64 | File plus fields / raw bytes / text encoding with roughly 33% overhead |
| `Cache-Control` / `ETag` / `If-None-Match` / `304` | Reuse rules / validator / conditional request / reuse cached body |
| `200` / `201` / `204` | Success / creation / success without a body |

---

[[HTTP_Request_Methods|← Request methods]] · [[00_HTTP_Index|Course index]]
