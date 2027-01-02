---
title: "S3 Event Notifications"
aliases:
  - "RustFS Webhook Notifications"
  - "S3: урок 17"
tags:
  - s3
  - rustfs
  - events
  - course
---

# S3 Event Notifications

An **event notification** tells a consumer that an object changed. A photo upload can return as soon as storage succeeds while a worker creates the thumbnail later. A successful PUT proves nothing about thumbnail readiness.

## Route an event

The event describes the change. A worker that needs the bytes retrieves them through S3 with its own permissions. Configure a **destination** to receive messages and a **bucket rule** to select events such as `s3:ObjectCreated:*`, optionally filtered by a prefix such as `incoming/`.

AWS S3 can target Amazon Simple Queue Service (SQS), Simple Notification Service (SNS), Lambda or EventBridge. A generic HTTP webhook needs an intermediary there. RustFS documents direct webhook targets referenced through `QueueConfigurations`. This field name alone does not imply an AWS queue.

A durable queue can buffer work during downtime and distribute jobs across consumers. An HTTP acknowledgment only records what the receiver chose to acknowledge. Persist a job before acknowledging it if losing work is unacceptable.

## Handle duplicates and reordering

AWS designs for **at least once** delivery. Expect late, duplicated and out-of-order events. Make the worker idempotent so that processing the same record twice cannot create a second charge or duplicate thumbnail.

- Decode the URL-encoded object key before using it.
- When available, read the indicated [[S3_Versioning|version ID]] to avoid processing a later replacement.
- For AWS records, compare `sequencer` values only for events on the same key. Check RustFS delivery and message semantics separately.

> [!warning] Avoid recursive processing
> Writing a thumbnail into the watched prefix can trigger another thumbnail job. Restrict the input rule to `incoming/` and write to `processed/`, or use separate buckets.

## Receive a local webhook

Use [[RustFS_Local_Deployment|RustFS in Docker Compose]], fish and [[S3_AWS_CLI_Setup|a local AWS CLI profile]]. Create a dedicated `s3-course-events` bucket in Console. Check the configuration names and target identifier against the installed RustFS build.

### 1. Start the receiver

Save `receiver.py` next to `compose.yaml`. It answers a HEAD probe and prints each POST body. Use only synthetic events in this logging experiment.

```python
from http.server import BaseHTTPRequestHandler, HTTPServer
class Receiver(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200); self.end_headers()
    def do_POST(self):
        print(self.rfile.read(int(self.headers['Content-Length'])).decode(), flush=True)
        self.send_response(204); self.end_headers()
HTTPServer(('0.0.0.0', 8080), Receiver).serve_forever()
```

Add this service under the existing `services` key.

```yaml
  receiver:
    image: python:3.12-alpine
    command: python /receiver.py
    volumes:
      - ./receiver.py:/receiver.py:ro
```

Merge these variables into the existing `rustfs` service environment.

```yaml
      RUSTFS_NOTIFY_ENABLE: "true"
      RUSTFS_NOTIFY_WEBHOOK_ENABLE_PRIMARY: "on"
      RUSTFS_NOTIFY_WEBHOOK_ENDPOINT_PRIMARY: http://receiver:8080/events
      RUSTFS_OUTBOUND_ALLOW_ORIGINS: http://receiver:8080
```

Keep the services on the same Compose network. The name `receiver` resolves inside that network. Inside RustFS, `localhost` would point to RustFS itself.

Start the receiver and apply the service changes without deleting volumes.

```bash
docker compose up -d receiver
docker compose up -d rustfs
```

### 2. Attach a bucket rule

Save the following as `notification.json`. This example listens to every creation in its dedicated bucket.

```json
{"QueueConfigurations":[{"Id":"lesson17","QueueArn":"arn:rustfs:sqs:us-east-1:primary:webhook","Events":["s3:ObjectCreated:*"]}]}
```

> [!warning] This operation replaces the entire notification configuration
> Use the fresh test bucket. For a shared bucket, preserve existing rules and merge changes before applying them.

```bash
aws --endpoint-url http://127.0.0.1:9000 --region us-east-1 s3api put-bucket-notification-configuration --bucket s3-course-events --notification-configuration file://notification.json
printf 'event test\n' > event.txt
aws --endpoint-url http://127.0.0.1:9000 --region us-east-1 s3 cp event.txt s3://s3-course-events/incoming/event.txt
docker compose logs --tail=20 receiver
```

### 3. Verify delivery

Find a creation event for bucket `s3-course-events` and key `incoming/event.txt` in the receiver's JSON. If nothing arrives, check RustFS logs, receiver reachability and the webhook resource name (ARN) for your version. Saving a rule alone proves no delivery.

The receiver demonstrates HTTP delivery only. It performs no thumbnail work and provides no evidence about queue recovery after a crash.

## Exercises

1. Replay a saved message conceptually. Which combination of bucket, key, version and event information would prevent duplicate processing?
2. Add `s3:ObjectRemoved:*` to the existing test rule. Delete only the disposable test object and compare the new record with the creation event. In a versioned bucket, distinguish a new delete marker from removal of a specific version.
3. Explain what happens if the worker crashes between acknowledging a webhook and persisting the job.

**Check your result.** Identify the rule, destination and worker separately. Confirm actual delivery, account for overwrites and show why the output cannot trigger an endless loop.

## Sources

- [AWS S3 event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [AWS event message structure](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-content-structure.html)
- [RustFS event notifications](https://docs.rustfs.com/en/operations/event-notifications)

The original course materials record a documentation check on 2026-10-20.
