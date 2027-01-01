---
title: "06 HTTP in Production with FastAPI"
aliases:
  - "FastAPI Behind a Reverse Proxy"
  - "HTTP Version Negotiation in Production"
tags:
  - http
  - backend
  - fastapi
  - reverse-proxy
---

# 06 HTTP in Production with FastAPI

A browser reports HTTP/3 for `GET /users`, but Uvicorn logs HTTP/1.1 for the same request. **Both observations can be correct.** Trace the request across the reverse proxy to see which version each connection uses.

## Follow one request across two connections

```text
Browser
   │  1. HTTP/3 over QUIC over UDP, port 443
   ▼
Caddy (reverse proxy)
   │  2. HTTP/1.1 over TCP, port 8000
   ▼
Uvicorn
   │  ASGI request scope and events
   ▼
FastAPI → GET /users → {"users":[]}
```

Caddy terminates the public connection. It reads the request and sends a corresponding request on a separate connection to Uvicorn. The two connections can have different lifetimes, protocol versions and [[05_HTTP_Message_Framing|message boundaries]].

Uvicorn implements the **Asynchronous Server Gateway Interface (ASGI)**. It passes the method, path, headers and HTTP version to the application in a request scope. Body bytes arrive through events. The route can work with the same logical request regardless of how the browser split its data into frames.

| Component | What it controls |
| --- | --- |
| Operating system and firewall | Which sockets can receive traffic and which ports are reachable |
| Reverse proxy or load balancer | Public HTTP versions, certificates, Transport Layer Security (TLS), QUIC, connection reuse, routing and upstream selection |
| ASGI server | Parsing the upstream request and running the Python application |
| FastAPI route | Validation, business rules and response data |

The proxy can also handle timeouts, compression, rate limits, load balancing and access logs. Other deployments use nginx, Envoy, HAProxy, Cloudflare, a cloud load balancer or an ingress controller. Check which component terminates each connection and which protocols its build and configuration support.

## Run the same routes behind Caddy

Save this as `main.py` in an environment with FastAPI and Uvicorn installed.

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/users")
async def users():
    return {"users": []}


@app.get("/")
async def root():
    return {"hello": "world"}
```

Start Uvicorn on the loopback interface. This example assumes Caddy shares the same network namespace.

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second terminal, check the upstream directly.

```bash
curl -sS http://127.0.0.1:8000/users
```

```json
{"users":[]}
```

Use this Caddyfile with a domain you control in place of `example.com`. Point the domain at the proxy and ensure Caddy can obtain or load a valid certificate.

```caddyfile
example.com {
    reverse_proxy 127.0.0.1:8000
}
```

For conventional HTTPS on port 443, check both the listeners and the network rules, including cloud security groups.

| Public listener | Transport | Possible HTTP versions |
| --- | --- | --- |
| `443/tcp` | TLS over TCP | HTTP/1.1 and HTTP/2 |
| `443/udp` | QUIC over UDP | HTTP/3 |

Opening TCP port 443 leaves UDP port 443 unchanged. A working HTTP/2 request therefore tells you very little about QUIC reachability.

## How the client chooses a protocol

**Over TCP**, the client can offer application protocols during the TLS handshake using Application-Layer Protocol Negotiation (ALPN).

```text
Client offers    h2, http/1.1
Server selects   h2
Connection uses  HTTP/2
```

A client that offers only HTTP/1.1 can still reach the same endpoint if the server accepts it. In client code, a setting such as the following may simply permit HTTP/2. Check the library's fallback rules before treating the setting as a requirement.

```python
# Illustrative client configuration
client = SomeHttpClient(enable_http2=True)
```

**Over QUIC**, the client uses the ALPN identifier `h3`. One way it can discover this option is through a response received over HTTP/1.1 or HTTP/2.

```http
Alt-Svc: h3=":443"
```

The client can now try a separate [[04_HTTP_3_And_QUIC|QUIC connection]] to the same host on UDP port 443. If UDP is blocked, a client that allows fallback can still use HTTP/2 or HTTP/1.1 over TCP. An HTTP/3-only client will fail in that situation.

## Verify the public connection

Run `curl --version` and check for `HTTP2` and `HTTP3` in the feature list. With curl 7.88.0 or later and both features available, substitute your deployed URL below.

```bash
url=https://example.com/users
for mode in --http1.1 --http2 --http3-only; do
    echo "$mode"
    curl "$mode" -sS -o /dev/null -w 'HTTP/%{http_version} %{response_code}\n' "$url"
done
```

A successful test of all three versions looks like this.

```text
--http1.1
HTTP/1.1 200
--http2
HTTP/2 200
--http3-only
HTTP/3 200
```

Check the **reported version** as well as the status. With `--http2`, a successful HTTP/1.1 fallback can also return `200`. For a separate fallback test, repeat the request with `--http3` from a network where UDP port 443 is unavailable.

For logging, metrics or performance tests, record the public protocol at the proxy. In a FastAPI handler that accepts a `Request`, `request.scope["http_version"]` describes the request received by the ASGI server. Compare the two logs using a shared request ID.

## Further reading

- [Caddy protocol settings](https://caddyserver.com/docs/caddyfile/options#protocols) and [reverse proxy configuration](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy)
- [HTTP/3 endpoint discovery in RFC 9114](https://www.rfc-editor.org/rfc/rfc9114.html#section-3.1)
- [ASGI HTTP request scope](https://asgi.readthedocs.io/en/latest/specs/www.html#http-connection-scope) and [curl protocol options](https://curl.se/docs/manpage.html#--http3-only)

## Practice

The direct upstream check succeeds. The public endpoint returns `HTTP/2 200` with `--http3`, but `--http3-only` times out. Which part of the deployment would you inspect first?

> [!success]- Check your answer
> Check the public QUIC listener and the UDP path to port 443, including firewalls and load balancers. The HTTP/2 result shows that TCP fallback worked. Try a second network to distinguish a client-side restriction from an issue at the proxy. The FastAPI route already served the request.

---

[[05_HTTP_Message_Framing|← Lesson 05]] · [[00_HTTP_Index|Course index]] · [[HTTP_Request_Methods|Request methods →]]
