---
title: "SSE-S3 vs SSE-KMS in RustFS"
aliases:
  - "S3 Encryption Key Selection"
  - "S3: SSE-S3 vs SSE-KMS"
tags:
  - s3
  - rustfs
  - encryption
  - kms
---

# SSE-S3 vs SSE-KMS in RustFS

Choose **SSE-S3** when the RustFS default key suits every new object. Choose **SSE-KMS** when a bucket or an individual upload must name a specific key. Both modes support key rotation with Vault Transit.

## Compare key selection

Assume [[S3_SSE_KMS|Vault Transit]] is configured and **Default SSE Key** is `rustfs-default-key`. Each object has its own data encryption key (DEK). A key encryption key (KEK) protects that DEK through [[S3_KMS_And_Envelope_Encryption|envelope encryption]].

| Decision | SSE-S3 | SSE-KMS |
| --- | --- | --- |
| API value | `AES256` | `aws:kms` |
| Which KEK protects a new DEK? | Global default configured in RustFS | Bucket default or explicit key ID on PUT |
| Can the uploader select a different KEK for each object? | No | Yes, subject to permissions and policy |
| Can Vault Transit rotate the selected key? | Yes | Yes, independently for each key |

With [[S3_SSE_S3|SSE-S3]] enabled on two buckets in the same cluster, ordinary uploads use the same global KEK in this setup. Their DEKs remain distinct. With SSE-KMS, a bucket can select a default key for new writes, and an explicit request can select another permitted key.

## Select keys by prefix

Suppose an application must separate financial reports from patent documents.

```text
finance/* → finance-key
patents/* → patents-key
```

The bucket encryption settings in this RustFS setup have no built-in prefix routing rule. The application selects a key ID while uploading. Use an [[S3_AWS_CLI_Setup|AWS CLI lab profile]], a private test bucket named `my-bucket`, a local `report.pdf` and existing KMS keys named `finance-key` and `patents-key`. Use fresh object names to avoid replacing data.

```bash
aws --endpoint-url http://127.0.0.1:9000 s3api put-object \
  --bucket my-bucket \
  --key finance/report.pdf \
  --body report.pdf \
  --server-side-encryption aws:kms \
  --ssekms-key-id finance-key
```

For `patents/report.pdf`, pass `--ssekms-key-id patents-key`. Inspect both writes using `head-object` and compare the reported key IDs where the server exposes them. An application convention alone cannot force other writers to follow the mapping.

## Rotate without losing old data

Vault Transit can create a new version of the key material while keeping the same key ID. New operations can use the new version. Preserve older versions as long as wrapped DEKs still depend on them. Rotation by itself leaves previously stored object bytes unchanged.

**Selection rule.** If the only requirement is rotation, either mode can meet it in this setup. If finance and patents need independently controlled keys within a bucket, select SSE-KMS and supply the appropriate ID on each upload.
