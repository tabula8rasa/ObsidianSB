---
title: "S3 Checksums"
aliases:
  - "S3 Data Integrity"
  - "S3: урок 10"
tags:
  - s3
  - rustfs
  - checksums
  - course
---

# S3 Checksums

A **checksum** is a value calculated from a sequence of bytes. To verify an archive before deleting your local copy, compare the downloaded bytes against a trusted digest recorded before the transfer.

## What a match establishes

A successful HTTP response reports a completed operation. Equal sizes alone can hide changed bytes. A matching digest is evidence about the specific bytes checked at that moment. A later overwrite can change the key again.

MD5 produces a 128-bit result. SHA-256 produces a 256-bit result. Compare values computed by the same algorithm over the same bytes. MD5 is useful for interpreting older S3 behavior but unsuitable for resisting deliberate collisions. Use SHA-256 for the independent reference in this experiment.

Keep that reference separately. A digest alone cannot establish authorship if the same actor can replace the file and its reference. Also check the representation. Linux tools commonly print hexadecimal while S3 checksum fields encode digest bytes in Base64.

## Why a tag can differ from a checksum

In AWS S3 general purpose buckets, a single PUT with plaintext or SSE-S3 can yield an [[S3_ETag|ETag]] matching the content MD5. Multipart uploads, SSE-KMS and SSE-C break this assumption. The same source bytes can get different tags when the upload method changes. Avoid using ETags as universal deduplication keys.

## Explicit S3 checksum fields

AWS S3 supports explicit algorithms including SHA-256 and cyclic redundancy checks (CRCs). When a client supplies an expected checksum, S3 can calculate its own value and reject a mismatch with an error such as `BadDigest`.

- `FULL_OBJECT` describes a digest of all object bytes.
- `COMPOSITE` combines part checksums. AWS uses a composite for multipart SHA-256. Direct comparison against `sha256sum` of the whole file is invalid.

With checksum mode enabled, HEAD or GET can return a stored checksum. HEAD retrieves metadata and does not independently read back the payload. A custom `x-amz-meta-sha256` string also imposes no content validation on the server.

Check support for the algorithm, checksum type and request mode against your installed RustFS build. The local comparison below works independently of those optional fields.

## Verify a round trip on RustFS

Use a [[RustFS_Local_Deployment|local RustFS instance]], the [[S3_AWS_CLI_Setup|lab profile]], `fish`, `sha256sum` and `md5sum`. Use a fresh directory and reserve `lesson10/integrity.txt` in the writable test bucket `s3-course-lesson1`.

```fish
set -gx AWS_PROFILE rustfs-lab
printf 'Integrity check\n' > integrity.txt
md5sum integrity.txt
sha256sum integrity.txt
aws --endpoint-url http://127.0.0.1:9000 s3api put-object \
    --bucket s3-course-lesson1 --key lesson10/integrity.txt --body integrity.txt
aws --endpoint-url http://127.0.0.1:9000 s3api get-object \
    --bucket s3-course-lesson1 --key lesson10/integrity.txt downloaded-integrity.txt
sha256sum integrity.txt downloaded-integrity.txt
```

Save the original SHA-256 output. Compare the PUT response’s ETag to the MD5 value, removing only the enclosing quotes for this comparison. A match describes this upload alone.

Both SHA-256 values should match the saved reference. Now alter the downloaded file locally.

```fish
printf X >> downloaded-integrity.txt
sha256sum integrity.txt downloaded-integrity.txt
```

Expect the second digest to change. The object in RustFS remains untouched.

## Exercises

1. Repeat with a multipart object and its original local file. The [[S3_Multipart_Upload|12 MiB experiment]] provides a reproducible pair. Compare SHA-256 independently of ETag format.
2. Explain why storing the reference alongside the object under the same write permissions weakens the check.
3. Plan a response to a mismatch. Preserve the original, check for local edits, verify the intended key and version, and investigate concurrent overwrites before retrying.

## Result checklist

- [ ] I compared an ETag and an explicit checksum without assuming they are interchangeable.
- [ ] I observed both matching and deliberately mismatched digests.
- [ ] I can distinguish full-object and composite checksums.
- [ ] I can distinguish AWS documentation from observed RustFS behavior.

A checksum can reveal a discrepancy. Recovery still requires a valid copy or [[S3_Versioning|retained version]].

The original course checked the documentation on 2026-10-20.

## Sources

- [AWS S3 — Checking upload integrity](https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity-upload.html)
- [AWS S3 API — Object ETags and checksum types](https://docs.aws.amazon.com/AmazonS3/latest/API/API_Object.html)
- [AWS S3 API — HeadObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_HeadObject.html)
- [RustFS documentation](https://docs.rustfs.com/en/)
