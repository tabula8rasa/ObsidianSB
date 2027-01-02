---
title: "S3 Streaming"
aliases:
  - "Streaming with boto3"
  - "S3: урок 19"
tags:
  - s3
  - rustfs
  - boto3
  - streaming
  - multipart
  - python
  - course
---

# S3 Streaming

**Streaming** processes bytes in bounded chunks. This experiment uploads 32 MiB to RustFS in four parts and reads the resulting object back in chunks of up to 1 MiB.

## Three separate choices

Calling `open("big.bin", "rb").read()` materializes the entire file in memory. A backend handling several concurrent transfers can then need memory proportional to the sum of file sizes. Reading in chunks bounds each application read, although SDK queues and concurrent requests still allocate buffers.

| Mechanism | Question it answers |
| --- | --- |
| Streaming | How does the application consume bytes and allocate memory? |
| [[S3_Multipart_Upload\|Multipart upload]] | Which requests publish one object in parts? |
| Parallel transfers | How many operations can run at the same time? |

A single HTTP request can carry a stream. A multipart client can still buffer the entire file if implemented that way.

## Transfer manager settings

In [[S3_Python_boto3|boto3]], `upload_file`, `upload_fileobj` and `download_file` manage transfers. For the classic transfer manager, `TransferConfig` controls four choices.

- `multipart_threshold` sets the file size at which the manager chooses multipart.
- `multipart_chunksize` sets the requested part size.
- `max_concurrency` limits simultaneous transfer requests.
- `use_threads` enables or disables multithreaded transfer.

For a multipart upload the manager calls `CreateMultipartUpload`, submits multiple `UploadPart` requests and then issues `CompleteMultipartUpload`.

## Transfer a 32 MiB file

Use a [[RustFS_Local_Deployment|local RustFS instance]], a writable lab bucket `s3-course-lesson1`, the [[S3_AWS_CLI_Setup|rustfs-lab profile]], Python 3.8 or newer and `fish`. Use a fresh directory. The commands resize `big.bin` and replace `copy.bin` and the test object.

```fish
set -gx AWS_PROFILE rustfs-lab
mkdir -p ~/s3-course/lesson-19
cd ~/s3-course/lesson-19
truncate -s 32M big.bin
python -m venv .venv
source .venv/bin/activate.fish
python -m pip install boto3
```

`truncate` creates a test file without allocating a 32 MiB Python buffer. Save the following as `lesson19.py`.

```python
from contextlib import closing
from pathlib import Path
import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config

BUCKET = "s3-course-lesson1"
KEY = "lesson19/big.bin"
MIB = 1024 * 1024

s3 = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:9000",
    region_name="us-east-1",
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
    ),
)

transfer = TransferConfig(
    multipart_threshold=8 * MIB,
    multipart_chunksize=8 * MIB,
    max_concurrency=2,
)

s3.upload_file("big.bin", BUCKET, KEY, Config=transfer)
print("Uploaded:", s3.head_object(Bucket=BUCKET, Key=KEY)["ContentLength"])

response = s3.get_object(Bucket=BUCKET, Key=KEY)
with closing(response["Body"]) as source, open("copy.bin", "wb") as target:
    while chunk := source.read(MIB):
        target.write(chunk)

print("Downloaded:", Path("copy.bin").stat().st_size)
```

Run the script and compare both files.

```fish
python lesson19.py
sha256sum big.bin copy.bin
cmp big.bin copy.bin
```

Expected script output follows.

```text
Uploaded: 33554432
Downloaded: 33554432
```

The SHA-256 digests should match and `cmp` should exit successfully without output. Equal sizes alone cannot demonstrate equal contents.

## How the data moves

```mermaid
flowchart LR
    F[Local big.bin] --> T[boto3 transfer manager]
    T -->|UploadPart 1| R[RustFS]
    T -->|UploadPart 2| R
    T -->|UploadPart 3| R
    T -->|UploadPart 4| R
    R -->|GET response stream| D[Read up to 1 MiB]
    D --> C[copy.bin]
```

With 8 MiB parts, 32 MiB takes four parts. The classic manager can transfer up to two concurrently here. All four belong to **one** object. Confirm the actual requests in logs if your SDK selects another transfer backend.

`get_object` returns a `StreamingBody` in `Body`. `read(MIB)` consumes at most 1 MiB per iteration. The `closing` context releases the network stream. Calling `Body.read()` without a size would instead collect all remaining bytes.

boto3 manages splitting, parallelism and buffers. The server publishes the object and controls its own physical storage. Multipart parts have no one-to-one relationship with [[RustFS_Erasure_Coding|erasure coding shards]].

> [!warning] Incomplete uploads
> Parts remain unpublished until completion. Clean up abandoned sessions with `AbortMultipartUpload` or a supported lifecycle rule.

## Exercises

1. Compare transfer time with `max_concurrency` set to `1` and `4`. Record the transfer backend and machine details.
2. Set `multipart_threshold=64 * MIB`. Explain why the 32 MiB file now falls below the threshold.
3. Read `256 * 1024` bytes per iteration. Which application allocation changed? Which upload settings stayed the same?

## Review

- [ ] I can explain why a stream can use a single request.
- [ ] I can distinguish the threshold from the part size and concurrency limit.
- [ ] I can consume and close a response body without collecting all bytes.
- [ ] I can distinguish API parts from physical shards.

The original course checked the documentation on 2026-10-28. Memory use and throughput depend on the manager and environment.

## Sources

- [Boto3 — File transfer configuration](https://docs.aws.amazon.com/boto3/latest/guide/s3.html)
- [Boto3 — upload_fileobj](https://docs.aws.amazon.com/boto3/latest/reference/services/s3/client/upload_fileobj.html)
- [Boto3 — get_object and StreamingBody](https://docs.aws.amazon.com/boto3/latest/reference/services/s3/client/get_object.html)
- [RustFS — Python SDK Guide](https://docs.rustfs.com/en/developer/sdk/python)
