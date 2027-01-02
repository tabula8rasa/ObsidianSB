---
title: "S3 Concurrent Writes"
aliases:
  - "Conditional Writes"
  - "Optimistic Concurrency in S3"
  - "S3: урок 20"
tags:
  - s3
  - rustfs
  - etag
  - reliability
  - boto3
  - python
  - course
---

# S3 Concurrent Writes

Two clients editing the same key can both receive successful PUT responses while one edit disappears from the current object. **Conditional writes** let the service check the current state as part of the write.

## Choose the condition

Suppose backend A reads `report.txt`, then backend B replaces it before A saves. Even a HEAD immediately before A’s PUT leaves time for B to intervene. In AWS S3, a condition on the PUT itself closes that gap.

| Intent | boto3 argument | Expected outcome |
| --- | --- | --- |
| Create only while the key has no current data object | `IfNoneMatch="*"` | A second create fails while the object exists. |
| Update only if the current tag matches the one read | `IfMatch=etag` | A stale update fails if the current tag differs. |

An unmet precondition normally gives `412 Precondition Failed`. Some races can give `409 Conflict`. Inspect the actual state and the operation before retrying. An [[S3_ETag|ETag]] is a comparison token. It cannot identify every historical version, and it need not equal the file’s MD5.

## Try a create-once write on RustFS

Use a [[RustFS_Local_Deployment|local RustFS instance]], the [[S3_AWS_CLI_Setup|local profile]], Python 3 and `fish`. Reserve the unused test keys `lesson20/once.txt` and `lesson20/report.txt` in bucket `s3-course-lesson1`. The experiment deliberately replaces the second object. Avoid valuable data even if you expect conditions to protect it.

```fish
set -gx AWS_PROFILE rustfs-lab
python -m venv .venv
source .venv/bin/activate.fish
python -m pip install boto3
```

Save the following as `writers.py`. It simulates two writers in a fixed order so the test does not depend on timing.

```python
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

s3 = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:9000",
    region_name="us-east-1",
    config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
)
bucket = "s3-course-lesson1"


def expect_rejection(**request):
    try:
        s3.put_object(**request)
    except ClientError as error:
        status = error.response["ResponseMetadata"]["HTTPStatusCode"]
        print(status, error.response["Error"]["Code"])
        if status != 412:
            raise
    else:
        raise RuntimeError("The server accepted a conflicting write")


once = dict(Bucket=bucket, Key="lesson20/once.txt", Body=b"once", IfNoneMatch="*")
s3.put_object(**once)
expect_rejection(**once)

report = dict(Bucket=bucket, Key="lesson20/report.txt")
s3.put_object(**report, Body=b"original", IfNoneMatch="*")
etag = s3.head_object(**report)["ETag"]  # A observes the original state.
s3.put_object(**report, Body=b"written by B")
expect_rejection(**report, Body=b"written by A", IfMatch=etag)

with s3.get_object(**report)["Body"] as body:
    assert body.read() == b"written by B"
print("B's update survived")
```

Run `python writers.py` once with fresh keys. On a compatible build expect two `412` responses, followed by `B's update survived`. On a rerun, use two new keys. Otherwise the first create correctly encounters an existing object.

A client-side parameter error can mean an older SDK rejected the argument before sending a request. A server-side rejection or unexpected success needs investigation on the installed RustFS build. Check both conditions separately before relying on them.

## Resolve conflicts explicitly

A writer that sees a stale tag should reread the current bytes, decide whether merging is appropriate and obtain the new tag for any proposed update. Repeating the original failed condition unchanged cannot merge edits.

If a response was lost, a failed second create alone cannot identify who wrote the existing object. Use a stable operation identifier and verify the stored result. [[S3_Versioning|Versioning]] can retain displaced versions, while [[S3_Errors_Retries_And_Timeouts|retry policy]] controls whether the client submits another attempt.

## Sources

- [AWS S3 — Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
- [RustFS — Python SDK Guide](https://docs.rustfs.com/en/developer/sdk/python)
