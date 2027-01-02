---
title: "S3 Server-Side Encryption with SSE-S3"
aliases:
  - "SSE-S3"
  - "S3 Managed Encryption"
  - "S3: урок 17"
tags:
  - s3
  - rustfs
  - security
  - sse-s3
  - encryption
  - course
---

# S3 Server-Side Encryption with SSE-S3

**SSE-S3** is server-side encryption with storage-managed keys. A client can request `AES256` for `secure.txt` without generating, sending or retaining an encryption key. RustFS receives the plaintext and decrypts it on authorized reads.

## Follow the data key

```mermaid
flowchart LR
    A[PutObject plaintext] --> B[RustFS encrypts with a new DEK]
    K[KMS master key] -->|Protects the DEK| B
    B --> C[(Encrypted object and wrapped key)]
```

RustFS creates a distinct data encryption key (DEK) per encrypted object. Its key management service (KMS) protects the DEK through [[S3_KMS_And_Envelope_Encryption|envelope encryption]]. On read, RustFS recovers the DEK with KMS and returns the original bytes to a caller with the required permissions.

> [!warning] Check the RustFS backend
> The documented RustFS implementation requires a working KMS even for SSE-S3. An accepted bucket encryption rule alone cannot establish whether a new write will succeed. Losing the required master key can make stored objects unreadable.

Server-side encryption leaves the storage service able to read the data. Use [[S3_TLS|TLS]] during transfer and [[S3_Access_Control|permissions]] to restrict readers.

## Choose per-object or bucket encryption

An explicit `PutObject` request can carry this header.

```http
x-amz-server-side-encryption: AES256
```

Alternatively, configure a bucket default for new writes that supply no encryption mode. In Console, create a fresh bucket called `lesson17`. Find **Encryption** or **Default encryption** in the bucket settings if exposed by your build. With an installed RustFS client `rc` and an alias named `rustfs` pointing to the lab, run the following commands.

```bash
rc bucket encryption set rustfs/lesson17 --mode sse-s3
rc bucket encryption info rustfs/lesson17
```

An updated default affects future writes. It leaves existing versions and their encryption requirements intact.

## Verify an actual write

1. Open **Server-Side Encryption (SSE) Configuration** in the [[RustFS_Local_Deployment|local Console]]. Record **Status**, **Health** and **Default SSE Key** in **KMS Status Overview**.
2. In fish with [[S3_AWS_CLI_Setup|AWS CLI credentials]], create the test file.

```fish
printf 'SSE-S3 test\n' > sse-s3.txt
set EP http://127.0.0.1:9000
```

If your lab uses HTTPS, set `EP` to `https://127.0.0.1:9000` and include `--ca-bundle tls/rustfs_cert.pem` in the AWS commands from the Compose directory.

Request SSE-S3 explicitly.

```bash
aws --endpoint-url $EP s3api put-object \
  --bucket lesson17 --key secure.txt --body sse-s3.txt \
  --server-side-encryption AES256
```

With `NOT CONFIGURED`, the write may fail. Record the actual error and verify the backend. The [[S3_SSE_KMS|Vault Transit lab]] shows one way to supply a test KMS. Repeat after it becomes healthy.

After a successful upload, inspect the metadata and download the object.

```bash
aws --endpoint-url $EP s3api head-object \
  --bucket lesson17 --key secure.txt
aws --endpoint-url $EP s3api get-object \
  --bucket lesson17 --key secure.txt sse-s3-downloaded.txt
cmp sse-s3.txt sse-s3-downloaded.txt
```

Look for `ServerSideEncryption` with value `AES256` if the build returns it. A silent `cmp` confirms a successful round trip. The byte comparison alone cannot establish the on-disk representation.

## Exercises

- [ ] Record KMS status and the result of PUT, HEAD, GET and the comparison.
- [ ] With a bucket default enabled, upload a fresh key without an explicit mode and inspect HEAD. Which setting selected the mode?
- [ ] Explain why disabling the default leaves existing encrypted versions dependent on their keys.
- [ ] Predict the effect of a temporary KMS outage. Consider whether the needed key is cached.

See [[S3_SSE_S3_vs_SSE_KMS|SSE-S3 and SSE-KMS key selection]] for per-object key IDs.

## Sources

- [RustFS SSE-S3](https://docs.rustfs.com/en/security-compliance/encryption/sse-s)
- [RustFS SSE-KMS and KMS backends](https://docs.rustfs.com/en/security-compliance/encryption/kms)
- [Amazon S3 server-side encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/serv-side-encryption.html)

The original course materials record a documentation check on 2026-10-23.
