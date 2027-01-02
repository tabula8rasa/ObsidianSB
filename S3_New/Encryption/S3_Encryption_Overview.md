---
title: "S3 Encryption Overview"
aliases:
  - "S3 Encryption in Transit and at Rest"
  - "S3: урок 16"
tags:
  - s3
  - rustfs
  - encryption
  - cors
  - course
---

# S3 Encryption Overview

A browser uploading a photograph through a [[S3_Presigned_URLs|presigned URL]] crosses several security boundaries. Transport encryption protects the connection. Storage encryption protects the saved bytes. Authorization and browser policy decide who can perform the request and what the page can read.

## Which mechanism answers which question?

| Question | Mechanism | Observable evidence |
| --- | --- | --- |
| Can someone read traffic on this link? | [[S3_TLS\|Transport Layer Security (TLS)]] | HTTPS connection with a verified server certificate |
| How are stored bytes protected? | Server-side encryption (SSE) | Reported mode on a successful write and subsequent HEAD |
| May this caller upload the photo? | [[S3_Signature_V4\|Signature verification]] and [[S3_Access_Control\|access policy]] | Successful authorized PUT and refusal outside the grant |
| May JavaScript read the response? | [[S3_CORS\|Cross-Origin Resource Sharing (CORS)]] | Browser preflight when needed and CORS response headers |

An encrypted photo can still be public. A valid signed request can fail in JavaScript. Each control covers a different risk.

HTTPS protects traffic to the point where TLS terminates. If a reverse proxy terminates TLS, examine its connection to RustFS separately. The certificate must identify the endpoint the client uses. Keep the HTTP examples below on loopback with disposable test data.

## Who controls the encryption keys?

RustFS encrypts on write and decrypts on an authorized read when server-side encryption is active.

- [[S3_SSE_S3|SSE-S3]] lets the storage service select and manage keys. Its API value is `AES256`.
- [[S3_SSE_KMS|SSE-KMS]] uses a key management service (KMS). AWS KMS offers key permissions and auditing. RustFS documents Local, Vault KV2 and Vault Transit backends. The API name alone cannot identify the backend.
- [[S3_SSE_C|SSE-C]] requires the client to provide a key over HTTPS on write and read. Keep that key out of logs.

The AWS defaults described in the original material apply SSE-S3 to new objects and require explicit enablement of SSE-C for new general purpose buckets. Verify the configuration on the RustFS build you use. In the documented setup, even SSE-S3 requires a working KMS. A bucket may accept a rule and then reject an upload.

> [!warning] Plan for key recovery
> Restoring encrypted object bytes is only part of recovery. Preserve access to the [[S3_KMS_And_Envelope_Encryption|keys needed to decrypt them]].

## Test an encrypted write

Use a [[RustFS_Local_Deployment|local RustFS lab]], a configured [[S3_AWS_CLI_Setup|AWS CLI profile]], a fresh bucket named `lesson16` and a small `hello.txt`. Record the server version.

```bash
aws --endpoint-url http://127.0.0.1:9000 s3api put-object --bucket lesson16 --key encrypted.txt --body hello.txt --server-side-encryption AES256
```

On success, examine the reported mode and compare the returned bytes.

```fish
aws --endpoint-url http://127.0.0.1:9000 s3api head-object --bucket lesson16 --key encrypted.txt
aws --endpoint-url http://127.0.0.1:9000 s3api get-object --bucket lesson16 --key encrypted.txt downloaded.txt
cmp hello.txt downloaded.txt
```

Look for `AES256` and a silent `cmp`. A successful GET alone cannot prove how the disk stores bytes. On failure, record the error and check backend availability before concluding the API is unsupported.

## Compare browser permissions

Add `RUSTFS_CORS_ALLOWED_ORIGINS: "http://localhost:3000"` to the RustFS service environment in the lab Compose file. Apply with `docker compose up -d`.

```bash
curl -i -H 'Origin: http://localhost:3000' http://127.0.0.1:9000/
```

Repeat with port `4000`. A different scheme, host or port creates a different origin. Compare `Access-Control-Allow-Origin` separately from HTTP status. A page can also require permission for a specific method or header in an `OPTIONS` preflight. Use the [[S3_CORS|browser experiment]] to confirm the result, then restore the original setting.

## Self-check

- [ ] Record the encryption mode or failure and the KMS configuration.
- [ ] Explain the effect of losing the key backend on recovery.
- [ ] Compare the two origins and list the separate checks for a browser PUT.

## Sources

- [AWS server-side encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/serv-side-encryption.html)
- [AWS transport security](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryptionInTransit.html)
- [AWS CORS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cors.html)
- [RustFS encryption options](https://docs.rustfs.com/en/security-compliance/encryption)
- [RustFS SSE-S3 requirements](https://docs.rustfs.com/en/security-compliance/encryption/sse-s)
- [RustFS CORS configuration](https://docs.rustfs.com/en/administration/cors)

The original course materials record a documentation check on 2026-10-20.
