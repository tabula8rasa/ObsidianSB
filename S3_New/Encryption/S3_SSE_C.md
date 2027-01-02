---
title: "S3 Server-Side Encryption with Customer-Provided Keys"
aliases:
  - "SSE-C"
  - "S3 Customer-Provided Keys"
  - "S3: урок 19"
tags:
  - s3
  - rustfs
  - security
  - sse-c
  - encryption
  - course
---

# S3 Server-Side Encryption with Customer-Provided Keys

**SSE-C** lets a client supply a 256-bit Advanced Encryption Standard (AES) key while RustFS performs encryption. A client uploading `protected.txt` must retain that same key for future reads, even if it already has `s3:GetObject` permission.

## How the key travels

RustFS sees the key and plaintext during processing. It encrypts the stored bytes and does not retain the client key in plaintext for future reads. This differs from client-side encryption, where the client encrypts the bytes before upload. SSE-C requires no RustFS key management service (KMS).

| Request header | Value |
| --- | --- |
| `x-amz-server-side-encryption-customer-algorithm` | `AES256` |
| `x-amz-server-side-encryption-customer-key` | Base64 representation of the 32-byte key |
| `x-amz-server-side-encryption-customer-key-MD5` | Base64 representation of the MD5 digest of the key |

The digest checks key transmission. Object [[S3_Checksums|checksums]] and [[S3_Signature_V4|request signatures]] serve separate purposes. AWS CLI accepts a binary key via `fileb://` and constructs the required headers.

The **SSE Configuration** page configures KMS and Vault. SSE-C receives the key with each relevant request. A visible object in Console can remain unreadable through a Download button that cannot send those headers.

## Test with verified HTTPS

Use a [[S3_TLS|RustFS HTTPS endpoint]], [[S3_AWS_CLI_Setup|AWS CLI credentials]], fish and OpenSSL. In Console create a dedicated bucket called `lesson19`. Work privately in a fresh lab directory containing `tls/rustfs_cert.pem`.

> [!warning] Protect the key before generating it
> Use verified HTTPS even on loopback. Keep the key out of URLs, logs, Git and object metadata. Generating a new file with the same name overwrites the previous key and can make older objects unreadable.

```fish
openssl rand -out sse-c.key 32
chmod 600 sse-c.key
printf 'SSE-C private object\n' > sse-c.txt
set EP https://127.0.0.1:9000
```

### 1. Upload a test object

```fish
aws --ca-bundle tls/rustfs_cert.pem --endpoint-url $EP \
  s3api put-object --bucket lesson19 --key protected.txt \
  --body sse-c.txt --sse-customer-algorithm AES256 \
  --sse-customer-key fileb://sse-c.key
```

Check that PUT succeeded before testing failures. Keep the same credentials and endpoint throughout.

### 2. Omit the key

```fish
aws --ca-bundle tls/rustfs_cert.pem --endpoint-url $EP \
  s3api get-object --bucket lesson19 --key protected.txt no-key.txt
```

Expect a refusal. Record the error code and RustFS version.

### 3. Try another key

Generate a second key under a different filename. Keep the original intact.

```fish
openssl rand -out wrong-sse-c.key 32
chmod 600 wrong-sse-c.key
aws --ca-bundle tls/rustfs_cert.pem --endpoint-url $EP \
  s3api get-object --bucket lesson19 --key protected.txt \
  --sse-customer-algorithm AES256 \
  --sse-customer-key fileb://wrong-sse-c.key wrong-key.txt
```

The server should refuse to return the original data. Record the response separately from the missing-key case.

### 4. Supply the original key

```fish
aws --ca-bundle tls/rustfs_cert.pem --endpoint-url $EP \
  s3api get-object --bucket lesson19 --key protected.txt \
  --sse-customer-algorithm AES256 \
  --sse-customer-key fileb://sse-c.key downloaded.txt
cmp sse-c.txt downloaded.txt
```

Only this read should succeed. A silent `cmp` means that the downloaded bytes match the source.

## Application consequences

Maintain a secure mapping from object versions to keys. A plain [[S3_Presigned_URLs|presigned GET URL]] alone cannot supply the required headers. A recipient needs the key and a client capable of sending those headers. Changing a bucket's SSE-S3 or SSE-KMS default leaves existing SSE-C objects dependent on their original keys.

## Self-check

- [ ] Explain where encryption happens and who sees the plaintext.
- [ ] Compare the missing, incorrect and correct key results.
- [ ] Distinguish an S3 signing credential from the AES key. Explain why replacing a lost signing credential cannot recover a lost SSE-C key.

## Sources

- [RustFS SSE-C](https://docs.rustfs.com/en/security-compliance/encryption/sse-c)
- [AWS CLI binary parameters with fileb](https://docs.aws.amazon.com/cli/v1/userguide/cli-usage-parameters-file.html)
- [Amazon S3 SSE-C](https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerSideEncryptionCustomerKeys.html)

The original course materials record a documentation check on 2026-10-23.
