---
title: "S3 ETag"
aliases:
  - "Entity Tag"
  - "ETag Объекта"
tags:
  - s3
  - rustfs
  - etag
  - http
  - object-storage
---

# S3 ETag

An **entity tag (ETag)** is an opaque value returned by S3 that a client can use to test the state of an object. For example, a client that has already downloaded `report.txt` can ask for its contents only if the current tag differs.

## What a client can do with a tag

| Task | Request and interpretation |
| --- | --- |
| Check for a change | Save the tag from GET. Later request HEAD and compare tags without downloading the body. |
| Revalidate a cached copy | GET with `If-None-Match` and the cached tag. A match gives `304 Not Modified` without another body. |
| Avoid overwriting a concurrent update | On services supporting conditional PUT, send `If-Match` with the observed tag. A mismatched tag gives `412 Precondition Failed`. |
| Compare an MD5 value | Use this only where the provider documents that the tag equals the content MD5 for this upload mode. |

Keep the quotes returned with the tag when constructing [[S3_Conditional_Requests|conditional requests]]. Treat the tag as a comparison value. Two distinct stored versions can share one tag. Address a specific historical revision by its [[S3_Versioning|version ID]].

## Two writers and one object

Backend A reads `report.txt` with tag `E1`. Backend B writes different bytes, and the service returns tag `E2`. Backend A tries to save its earlier edit with `If-Match: E1`.

![[Pasted image 20261020134556.png|700]]

The server rejects A’s stale write with `412 Precondition Failed`. B’s content with tag `E2` remains current. A must reread the object before deciding how to apply the edit. Try this with [[S3_Concurrent_Writes|two simulated writers on RustFS]].

## Why ETag and MD5 can differ

For AWS S3 general purpose buckets, the relationship depends on how the object was uploaded.

| Upload method | Relationship to whole-file MD5 |
| --- | --- |
| Single `PutObject` with plaintext or [[S3_SSE_S3\|SSE-S3]] | The tag corresponds to the MD5 of the content. |
| [[S3_Multipart_Upload\|Multipart upload]] | The tag does not represent a whole-file MD5. |
| [[S3_SSE_KMS\|SSE-KMS]] or [[S3_SSE_C\|SSE-C]] | The tag does not represent the content MD5. |

Check the behavior of your specific RustFS release. A match on one test object does not establish a general rule. For independent verification, use [[S3_Checksums|explicit checksums]] such as SHA-256 or CRC32C when supported.

## Sources

- [AWS S3 API — Object ETags and checksum types](https://docs.aws.amazon.com/AmazonS3/latest/API/API_Object.html)
- [AWS S3 — Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
