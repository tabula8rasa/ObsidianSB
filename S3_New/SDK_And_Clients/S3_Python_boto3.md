---
title: "S3 with Python and boto3"
aliases:
  - "AWS SDK for Python"
  - "S3: урок 18"
tags:
  - s3
  - rustfs
  - boto3
  - python
  - course
---

# S3 with Python and boto3

**boto3** is the AWS software development kit (SDK) for Python. It lets a program call the S3 API on RustFS, inspect object metadata and retrieve the bytes it wrote.

## From a method call to a signed request

Once configured, a client can store five bytes with one call.

```python
s3.put_object(Bucket="s3-course-lesson1", Key="a.txt", Body=b"hello")
```

The underlying library, **botocore**, constructs the HTTP request, signs it with [[S3_Signature_V4|Signature Version 4]] (SigV4), sends it and handles errors and retries. The configured storage service owns the object and decides how to place the bytes.

## Client and resource interfaces

| Python interface | Example | When to choose it |
| --- | --- | --- |
| `boto3.client("s3")` | `client.put_object(...)` | Direct access to API operations such as `head_object` and `list_objects_v2`. Useful for learning the API or building a backend. |
| `boto3.resource("s3")` | `resource.Object(bucket, key).put(...)` | Python wrappers such as `Bucket` and `Object` when working with object methods is convenient. |

Both examples issue S3 requests. A client and a resource are Python interfaces. Buckets and objects are entities in storage.

## Configure the connection

| Parameter | Lab value | Purpose |
| --- | --- | --- |
| `endpoint_url` | `http://127.0.0.1:9000` | RustFS API address. Port `9001` serves the Console in this lab. |
| `region_name` | `us-east-1` | Region used by the client and signer |
| Credentials | Local access key and secret key | Identity and signing |
| `signature_version` | `s3v4` | Signing algorithm |
| `addressing_style` | `path` | Produces `http://127.0.0.1:9000/bucket/key` |

By default the SDK selects AWS endpoints. For this local deployment supply the RustFS URL and use path-style addressing. Region and bucket addressing on AWS depend on the service configuration. Test optional operations against your RustFS version.

boto3 can discover credentials through `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` or a named AWS CLI profile. Keep secrets out of source code and Git. Check for environment overrides before running the experiment.

## Upload and read a small file

Use a [[RustFS_Local_Deployment|local RustFS instance]] with a disposable bucket `s3-course-lesson1` and the [[S3_AWS_CLI_Setup|rustfs-lab profile]]. Use Python 3 and `fish`. The script writes local files and replaces the test key on subsequent runs.

```fish
set -gx AWS_PROFILE rustfs-lab
mkdir -p ~/s3-course/lesson-18
cd ~/s3-course/lesson-18
python -m venv .venv
source .venv/bin/activate.fish
python -m pip install boto3
aws configure list
```

Confirm that `aws configure list` shows the intended credential source. Save the following as `lesson18.py`.

```python
from pathlib import Path
import boto3
from botocore.config import Config

BUCKET = "s3-course-lesson1"
KEY = "lesson18/hello.txt"

s3 = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:9000",
    region_name="us-east-1",
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
    ),
)

Path("hello.txt").write_bytes(b"hello from boto3\n")
s3.upload_file("hello.txt", BUCKET, KEY)

info = s3.head_object(Bucket=BUCKET, Key=KEY)
print("Size:", info["ContentLength"])

s3.download_file(BUCKET, KEY, "downloaded.txt")
assert Path("hello.txt").read_bytes() == Path("downloaded.txt").read_bytes()
print("OK: downloaded bytes match")
```

```fish
python lesson18.py
```

Expected output with assertions enabled follows.

```text
Size: 17
OK: downloaded bytes match
```

Look for `lesson18/hello.txt` in RustFS. The final newline counts toward the 17 bytes.

## What the transfer manager does

```mermaid
sequenceDiagram
    participant P as Python / boto3
    participant R as RustFS S3 API
    P->>R: PUT /s3-course-lesson1/lesson18/hello.txt
    R-->>P: Write accepted
    P->>R: HEAD the object
    R-->>P: Metadata and size
    P->>R: GET the object
    R-->>P: Object bytes
```

The diagram shows the essential operations. A managed download can make additional requests. `upload_file` usually sends a small file in a single PUT and can select [[S3_Multipart_Upload|multipart upload]] for larger files. `head_object` returns metadata without the body. `download_file` manages the transfer to a local file.

The byte comparison is convenient for this tiny file. To handle large objects incrementally, see [[S3_Streaming|streaming with boto3]].

## Exercises

1. Change `KEY` to `lesson18/second.txt` and verify both keys exist.
2. Call `s3.list_objects_v2(Bucket=BUCKET, Prefix="lesson18/")` and print each `Key` in `Contents`.
3. In the local lab, try port `9001` for a read and explain the response. Restore the API port afterward.

## Review

- [ ] Which component stores the object and which signs requests?
- [ ] Where did this client obtain its keys?
- [ ] How do the client and resource interfaces represent the same write?
- [ ] Why does a region name alone fail to select the local endpoint?
- [ ] Which HTTP operations did the upload, metadata check and download require?

The original course checked the documentation on 2026-10-28. Confirm optional features on the installed RustFS build.

## Sources

- [RustFS — boto3 (Python)](https://docs.rustfs.com/en/developer/examples/boto3)
- [RustFS — Python SDK Guide](https://docs.rustfs.com/en/developer/sdk/python)
- [Boto3 — Session](https://docs.aws.amazon.com/boto3/latest/guide/session.html)
- [Boto3 — S3 upload_fileobj](https://docs.aws.amazon.com/boto3/latest/reference/services/s3/client/upload_fileobj.html)
