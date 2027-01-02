---
title: "S3 Errors, Retries and Timeouts"
aliases:
  - "S3 Client Reliability"
  - "S3: урок 20"
tags:
  - s3
  - rustfs
  - boto3
  - retry
  - reliability
  - python
  - course
---

# S3 Errors, Retries and Timeouts

A reliable S3 client distinguishes service responses from network failures and limits how long it waits. This experiment stops an isolated RustFS service, observes a bounded sequence of retries and checks recovery.

## Identify the failure

| Symptom | Likely cause | Next step |
| --- | --- | --- |
| `403 AccessDenied` | Insufficient rights | Check credentials and policy before trying again. |
| `404 NoSuchKey` | Missing object | Check bucket and key, or handle absence as expected. |
| `412 PreconditionFailed` | A write condition failed | Reread the state and resolve the conflict. |
| `503 SlowDown` | Temporary overload | Retry with backoff and a limit. |
| `EndpointConnectionError` or timeout | Connection or response failure | Check reachability and the remaining retry budget. |

botocore normally presents S3 error responses as `ClientError`. Inspect `error.response["Error"]["Code"]`. Transport failures use separate exception classes. A generic `BotoCoreError` can also indicate client configuration problems, so inspect the class name printed by the example.

## Set a retry budget

A **retry** submits the request again. `connect_timeout` limits connection establishment and `read_timeout` limits waiting on a socket read. Neither sets an end-to-end deadline across retries. **Backoff** increases the wait between attempts and **jitter** varies that wait to spread simultaneous clients out.

In `standard` mode botocore retries selected network failures, HTTP 5xx responses and throttling errors. Repeating an unchanged `AccessDenied` request rarely helps. In `botocore.config.Config`, `total_max_attempts=3` counts the initial request plus at most two retries. By contrast, `max_attempts` inside that configuration object counts retries only.

## A lost response after PUT

An operation is **idempotent** when replaying it has the same logical effect as performing it once. Suppose RustFS stored a PUT but its reply was lost. Repeating the same bytes under the same unversioned key can leave identical current content. With [[S3_Versioning|versioning]], the repeated request may create another version. A different writer could also have updated the key in the meantime.

Keep the intended key and data stable across attempts. For create-once workflows consider unique keys and [[S3_Concurrent_Writes|conditional writes]]. More complex workflows need application-level tracking of completed work.

## Observe retries in RustFS

Use Python 3, `fish`, a [[RustFS_Local_Deployment|local Docker Compose lab]] with service `rustfs` and a readable `s3-course-lesson1` bucket. Configure the [[S3_AWS_CLI_Setup|local AWS profile]]. In a fresh working directory, prepare the client.

```fish
set -gx AWS_PROFILE rustfs-lab
python -m venv .venv
source .venv/bin/activate.fish
python -m pip install boto3
```

Save the original course example as `lesson20.py`. Its diagnostic messages are preserved so that you can compare the output directly.

```python
import logging
import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

boto3.set_stream_logger("botocore.retries", logging.DEBUG)

s3 = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:9000",
    region_name="us-east-1",
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
        connect_timeout=2,
        read_timeout=3,
        retries={"mode": "standard", "total_max_attempts": 3},
    ),
)

try:
    s3.head_bucket(Bucket="s3-course-lesson1")
    print("RustFS доступен")
except ClientError as error:
    print("Ошибка S3:", error.response["Error"]["Code"])
except BotoCoreError as error:
    print("Сбой подключения после повторов:", type(error).__name__)
```

1. Run `python lesson20.py`. Expect `RustFS доступен`, meaning the bucket was reachable.
2. In another terminal, open the lab directory containing `compose.yaml`. **Stopping RustFS interrupts every client of this service.** Use only your isolated test instance. Run `docker compose stop rustfs`. Leave supporting services such as a key management service running.
3. Run `python lesson20.py` again. Observe retry logs followed by the final exception class. The client should stop after its budget is exhausted.
4. In the Compose terminal run `docker compose start rustfs`. Wait for readiness and rerun the Python script to verify recovery.

## How the SDK decides

```mermaid
flowchart TD
    A[Send HEAD] --> B{Outcome}
    B -->|Success| C[Return result]
    B -->|Permanent API error| D[Raise ClientError]
    B -->|Transient failure| E{Attempts remaining?}
    E -->|Yes| F[Backoff and jitter]
    F --> A
    E -->|No| G[Raise final exception]
```

The SDK can repeat eligible requests. The application still needs to record the final failure and decide whether to reschedule, reject or investigate the task.

## Exercises

1. Set `total_max_attempts` to `1`. Compare the number of attempts while RustFS is stopped.
2. Request a nonexistent bucket. Catch `ClientError` and print `error.response["ResponseMetadata"]["HTTPStatusCode"]` and `error.response["Error"]["Code"]`.
3. Try the create-once test in [[S3_Concurrent_Writes|concurrent writes]]. Explain whether a failed precondition should trigger an unchanged retry.

## Review

- [ ] I can distinguish an API error from a connection error.
- [ ] I can distinguish connection and read timeouts.
- [ ] I can explain the effect of backoff and a finite attempt budget.
- [ ] I can describe what a lost PUT response leaves uncertain.
- [ ] I can explain how versioning and conditional headers change replay behavior.

The original course checked the documentation on 2026-10-28. Verify retry behavior with your installed SDK and RustFS versions.

## Sources

- [Botocore — Config](https://docs.aws.amazon.com/botocore/latest/reference/config.html)
- [Boto3 — Error handling](https://docs.aws.amazon.com/boto3/latest/guide/error-handling.html)
- [Boto3 — Retries](https://docs.aws.amazon.com/boto3/latest/guide/retries.html)
- [AWS S3 — Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
- [RustFS — Python SDK Guide](https://docs.rustfs.com/en/developer/sdk/python)
