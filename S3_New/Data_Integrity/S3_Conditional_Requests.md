---
title: "S3 Conditional Requests"
aliases:
  - "Conditional GET"
  - "S3: урок 8"
tags:
  - s3
  - rustfs
  - http
  - object-storage
  - course
---

# S3 Conditional Requests

A **conditional request** asks the service to check a condition before performing an operation. For example, a client fetching six bytes from a large object can require that the current [[S3_ETag|entity tag]] still matches the tag it saw before starting the download.

## Conditions on GET

The table describes each condition used on its own.

| Header | When the service sends data | If the condition fails |
| --- | --- | --- |
| `If-Match: ETag` | Current tag matches | `412 Precondition Failed` |
| `If-None-Match: ETag` | Current tag differs | `304 Not Modified` |
| `If-Unmodified-Since` | The object has remained unchanged since the supplied time | `412 Precondition Failed` |
| `If-Modified-Since` | The object changed after the supplied time | `304 Not Modified` |

Use `If-Match` when every piece of a download must agree with the state you observed. Use `If-None-Match` to avoid downloading data already cached. Conditional writes have different failure semantics. See [[S3_Concurrent_Writes|create and update conditions]].

## Reproduce a match and a cache hit

Use a [[RustFS_Local_Deployment|local RustFS instance]], the [[S3_AWS_CLI_Setup|s3 wrapper for fish]] and a writable bucket `s3-course-lesson1`. Use a fresh directory and reserve `lesson08/data.txt` for this test. The example writes and then replaces that key.

```fish
printf '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ\n' > lesson08.txt
s3 s3api put-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --body lesson08.txt
```

Capture the tag, preserving its quotes. Run each GET separately.

```fish
set etag (s3 s3api head-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --query ETag --output text)
s3 s3api get-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --range bytes=10-15 --if-match $etag matched08.txt
s3 s3api get-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --if-none-match $etag unchanged08.txt
```

The first GET should produce `ABCDEF` in `matched08.txt`. The second should return `304` without a response body. The AWS CLI reports that status as a failed invocation. In a caching client, it means the cached copy is still usable.

## Reproduce a stale read

Keep `$etag` unchanged. Replace the test object with different bytes and retry the first GET.

```fish
printf '0123456789abcdef\n' > changed08.txt
s3 s3api put-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --body changed08.txt
s3 s3api get-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --range bytes=10-15 --if-match $etag stale08.txt
```

Expect `412` when the tag changes. Inspect the current tag with HEAD and compare it with `$etag`. If the service returns unexpected bytes, record the RustFS version and request details before relying on conditional reads.

## Build a safe parallel download

1. Use HEAD to capture the size and ETag. Divide the object into two [[S3_Range_Requests|byte ranges]].
2. Fetch both ranges with the same `If-Match` condition. Save the pieces separately.
3. On any failed condition, reject the assembly. Otherwise concatenate in offset order and compare against the original file.
4. Repeat with an overwrite between the requests. Explain which request failed and why.

When the exact historical revision matters, pin every request to its `versionId` in a [[S3_Versioning|versioned bucket]].
