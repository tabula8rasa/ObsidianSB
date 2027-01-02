---
title: "S3 Transport Security with TLS"
aliases:
  - "S3 TLS"
  - "RustFS HTTPS"
  - "S3: урок 16"
tags:
  - s3
  - rustfs
  - security
  - tls
  - https
  - course
---

# S3 Transport Security with TLS

**Transport Layer Security (TLS)** protects data between the endpoints of a connection. HTTPS carries HTTP over TLS. A client that verifies the certificate and server name can authenticate the server, detect changes to traffic and keep object bytes confidential in transit.

## Locate the termination point

```mermaid
flowchart LR
    C[Browser or S3 client] -->|HTTPS| R[RustFS]
    R --> D[(Object storage)]
```

If Nginx or Caddy terminates TLS, a separate connection carries data to RustFS.

```text
Client -- HTTPS --> Reverse proxy -- HTTP or HTTPS --> RustFS
```

A proxy using HTTP upstream leaves the second connection unencrypted. [[S3_Signature_V4|SigV4]] authenticates signed request elements. [[S3_Access_Control|Access policies]] govern permissions. [[S3_Encryption_Overview|Server-side encryption]] protects stored objects. Enabling HTTPS alone leaves the contents of the Docker volume unchanged.

## Configure HTTPS in RustFS

Both listeners in the documented lab use `RUSTFS_TLS_PATH` and the files `rustfs_cert.pem` and `rustfs_key.pem`. Configure the server environment independently of the SSE and OIDC pages.

| Listener | Original URL | TLS URL |
| --- | --- | --- |
| S3 API | `http://127.0.0.1:9000` | `https://127.0.0.1:9000` |
| Console | `http://127.0.0.1:9001` | `https://127.0.0.1:9001` |

### 1. Generate a short-lived certificate

Use fish, OpenSSL, curl and Firefox in a [[RustFS_Local_Deployment|local Docker Compose lab]]. Work beside `compose.yaml`. The commands create a self-signed certificate valid for seven days with `localhost` and `127.0.0.1` in the Subject Alternative Name (SAN).

> [!warning] Use a fresh lab directory
> The command replaces existing files of the same names. Verify the container user and group IDs before changing ownership. The example assumes both are `10001`. Keep the private key out of version control.

```bash
mkdir -p tls
openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 7 \
  -keyout tls/rustfs_key.pem -out tls/rustfs_cert.pem \
  -subj "/CN=localhost" \
  -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
chmod 600 tls/rustfs_key.pem
sudo chown 10001:10001 tls/rustfs_key.pem tls/rustfs_cert.pem
```

A production deployment needs a trusted certificate issuer and protected private key storage.

### 2. Mount the certificate and key

Merge these entries into the existing `rustfs` service in `compose.yaml`. Preserve the existing data volume, such as `rustfs-data:/data`, and existing environment variables. Avoid duplicate YAML keys.

```yaml
environment:
  RUSTFS_TLS_PATH: /opt/tls
volumes:
  - ./tls:/opt/tls:ro
```

Validate the file and recreate the service. Update any lab health checks that still use HTTP.

```bash
docker compose config -q
docker compose up -d
```

### 3. Verify both listeners

```bash
curl --cacert tls/rustfs_cert.pem -i https://127.0.0.1:9000/health
curl --cacert tls/rustfs_cert.pem -i https://127.0.0.1:9001/
```

The first call should establish a verified connection and reach the health route. The second checks Console TLS. Its HTTP status depends on routing. The `-k` option skips server authentication, so it cannot verify this setup.

Open `https://127.0.0.1:9001` in Firefox. Inspect the trust warning, the SAN and expiration. Confirm that this is your local certificate before accepting a site-specific lab exception.

## Use the new endpoint

- Point the AWS CLI at `https://127.0.0.1:9000` with `--ca-bundle tls/rustfs_cert.pem` from the lab directory. Configure backend clients to verify the certificate too.
- Generate [[S3_Presigned_URLs|presigned URLs]] using the intended HTTPS endpoint.
- Send [[S3_SSE_C|customer-provided keys]] only over verified HTTPS.
- Match the public HTTPS hostname and callback registered for [[RustFS_OIDC|OIDC login]].

## Self-check

- [ ] Verify both ports with certificate checking enabled.
- [ ] Identify the exposed link when a proxy forwards traffic over HTTP.
- [ ] Explain why a signed request still needs TLS and why stored bytes need a separate encryption policy.

## Sources

- [RustFS TLS configuration](https://docs.rustfs.com/en/integration/tls-configured)
- [RustFS TLS environment variables](https://docs.rustfs.com/en/reference/environment-variables)
- [Amazon S3 encryption in transit](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryptionInTransit.html)

The original course materials record a documentation check on 2026-10-23.
