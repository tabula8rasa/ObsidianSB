---
title: "S3 Object Storage"
aliases:
  - "S3: урок 1"
  - "Object Storage with RustFS"
tags:
  - s3
  - rustfs
  - object-storage
  - course
---

# S3 Object Storage

**Object storage** lets applications read and write named byte sequences over a network. If three application servers need the same report, each can fetch `docs/report.pdf` from the same bucket.

Use the [[00_S3_Index|S3 topic index]] to find a specific operation or lab.

## What identifies the report?

| Term | Example | Meaning |
| --- | --- | --- |
| Bucket | `reports` | A named container with its own settings and key space |
| Key | `docs/report.pdf` | The complete name of an object inside the bucket |
| Body | The PDF bytes | What the client uploads and downloads |
| Metadata | `Content-Type: application/pdf` | Attributes that describe the representation |
| Version ID | A value returned by the service | Identifies a specific version when combined with the bucket and key |

The pair `(bucket, key)` selects the current object on a given service. Two identical files uploaded under different keys are independently addressable. To select an older revision, supply its [[S3_Versioning|version ID]] as well.

A slash in `docs/report.pdf` lets a client group [[S3_Object_Keys_And_Listing|keys by prefix]]. A local file called `final.pdf` can supply the bytes. Neither the name on the laptop nor a directory on the storage server determines the key.

## How the storage models differ

| Model | What a client addresses | Typical change |
| --- | --- | --- |
| Block | A range of blocks on a device | Write selected blocks |
| File | A path and an open file | Write at an offset |
| Object | A bucket and key through an application programming interface (API) | Upload a replacement object |

With ordinary S3 operations, a [[S3_Range_Requests|range request]] reads selected bytes. It does not provide an in-place write at a file offset.

## Where RustFS fits

Amazon Simple Storage Service (S3) is a managed service. The [[S3_API|S3 API]] defines operations that other implementations can support. RustFS provides a self-hosted implementation with its own [[RustFS_Physical_Storage|disk layout]].

```text
Browser → application server ──┐
Worker  → application server ──┼→ RustFS S3 API (9000) → bytes and metadata
Report generator ──────────────┘
Administrator → RustFS Console (9001)
```

The uploader chooses a bucket and key and sends the bytes. RustFS checks access, stores the object and returns a result. A different application instance can then fetch it without access to the uploader's local disk. Adding application instances does not add storage redundancy.

## Try it on RustFS

Use any writable test bucket in the [[RustFS_Local_Deployment|local Console]]. Upload `hello.txt` once at the root and once under `notes/`. Download both and compare the bytes with `cmp`. Remove only the disposable root copy and download `notes/hello.txt` again.

**Check your model.** Explain why both downloads can match even though deleting one key leaves the other readable. Sketch how three backend instances would find the surviving object and which component would fail if the only storage disk failed.
