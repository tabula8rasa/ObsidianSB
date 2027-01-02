---
title: "S3 Cross-Origin Resource Sharing"
aliases:
  - "S3 CORS"
  - "RustFS Browser Access"
  - "S3: урок 20"
tags:
  - s3
  - rustfs
  - security
  - cors
  - browser
  - course
---

# S3 Cross-Origin Resource Sharing

**Cross-Origin Resource Sharing (CORS)** tells a browser when JavaScript on one origin may access a response from another. A page at `http://localhost:3000` and RustFS at `http://127.0.0.1:9000` differ in both host and port. Changing just the scheme, host or port changes the origin.

## Preflight and authorization

For certain cross-origin requests, including PUT, the browser asks permission before sending the actual request.

```mermaid
sequenceDiagram
    participant B as Browser
    participant R as RustFS API
    B->>R: OPTIONS with origin, method and header names
    R-->>B: Access-Control-Allow-* headers
    B->>R: Send actual request if preflight succeeds
    R-->>B: Response with CORS headers
```

| Header | What the browser checks |
| --- | --- |
| `Access-Control-Allow-Origin` | Which page origin may access the response |
| `Access-Control-Allow-Methods` | Which HTTP methods are permitted |
| `Access-Control-Allow-Headers` | Which request headers may be sent |
| `Access-Control-Expose-Headers` | Which additional response headers scripts may read |

A failed preflight can prevent even a [[S3_Presigned_URLs|presigned PUT]] from being sent. A simple GET may reach RustFS while its response remains inaccessible to JavaScript. RustFS checks [[S3_Access_Control|S3 permissions]] independently. The command-line client `curl` displays responses without enforcing CORS.

## Configure the S3 listener

AWS S3 supports bucket CORS rules. The RustFS configuration used here applies to a listener. The SSE Configuration and OIDC Providers screens control other features.

| Environment variable | Listener |
| --- | --- |
| `RUSTFS_CORS_ALLOWED_ORIGINS` | S3 API on port 9000 |
| `RUSTFS_CONSOLE_CORS_ALLOWED_ORIGINS` | Console on port 9001 |

In the documented setup an empty setting adds no general CORS headers. A wildcard allows arbitrary origins but cannot authorize credentialed browser requests. Prefer an explicit list.

In the [[RustFS_Local_Deployment|lab Compose file]], add this entry under the existing `environment` of `rustfs`.

```yaml
RUSTFS_CORS_ALLOWED_ORIGINS: "http://localhost:3000"
```

Apply the change from the Compose directory.

```bash
docker compose up -d
```

If [[S3_TLS|HTTPS]] is enabled, switch the API scheme to HTTPS, add `--cacert tls/rustfs_cert.pem` to curl, configure the corresponding AWS CLI CA bundle and ensure Firefox trusts the lab certificate.

## Compare two origins

Send the same request from the allowed origin and an unlisted one.

```bash
curl -i -H 'Origin: http://localhost:3000' \
  http://127.0.0.1:9000/
```

```bash
curl -i -H 'Origin: http://localhost:4000' \
  http://127.0.0.1:9000/
```

Compare `Access-Control-Allow-Origin` independently of S3 status. An anonymous call can return `403 AccessDenied` even with a matching origin.

Probe a PUT preflight.

```bash
curl -i -X OPTIONS http://127.0.0.1:9000/lesson20/example.txt \
  -H 'Origin: http://localhost:3000' \
  -H 'Access-Control-Request-Method: PUT' \
  -H 'Access-Control-Request-Headers: content-type'
```

Check whether the returned allow headers cover the requested origin, PUT and `content-type`. Missing permission can stop the browser at this step.

## Test with Firefox

1. Use a [[S3_AWS_CLI_Setup|local profile]] and Console to create a test bucket `lesson20` with a private `hello.txt`.
2. Generate a short-lived URL using `aws --endpoint-url http://127.0.0.1:9000 s3 presign s3://lesson20/hello.txt --expires-in 300`.
3. From an empty test directory run `python -m http.server 3000 --bind 127.0.0.1`. Open `http://localhost:3000` in Firefox.
4. Open **F12 → Console** and **Network**. Run the following and paste the private URL into the prompt.

```javascript
fetch(prompt("Presigned GET URL")).then(r => r.text()).then(console.log).catch(console.error)
```

Inspect the response body, request status and CORS headers. Remove the origin from the list, reapply Compose and repeat before the URL expires. Restore the lab configuration when done.

An HTTPS page requesting an HTTP resource may also encounter mixed-content restrictions. Check the browser's actual error before diagnosing CORS.

## Self-check

- [ ] Compare the two origins and the preflight response.
- [ ] Explain why `curl` can succeed while `fetch` cannot read the response.
- [ ] Distinguish an allowed browser origin from the caller's `s3:GetObject` grant.

## Sources

- [RustFS CORS configuration](https://docs.rustfs.com/en/administration/cors)
- [RustFS environment variables](https://docs.rustfs.com/en/reference/environment-variables)
- [Amazon S3 CORS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cors.html)

The original course materials record a documentation check on 2026-10-23.
