---
title: "Transactional Outbox"
aliases:
  - "Transactional Outbox Pattern"
  - "Outbox Pattern"
tags:
  - distributed-systems
  - transactions
  - microservices
  - postgresql
---

# Transactional Outbox

**Transactional Outbox** saves a business change and the event to publish in one database transaction. A separate process publishes the event later, so it survives a service crash.
![[Pasted image 20261231172844.png]]
## Will shuffling operations help?

The order service needs to save order `123` in PostgreSQL and publish `OrderCreated` to Kafka so billing can start. Either operation can succeed on its own.

| First operation | What goes wrong next? | Result |
| --- | --- | --- |
| Commit the order | The service crashes before sending the event. | Billing never hears about order 123. |
| Publish the event | PostgreSQL rolls back the insert. | Billing receives an order that does not exist. |

A PostgreSQL transaction cannot roll back a Kafka message. It can, however, roll back two inserts in the same database.

## Save the order and event together

Create an `outbox` table in the same database as `orders`. Each row represents one event. The `id` identifies the event, while `aggregate_id` identifies the order it concerns.

```sql
CREATE TABLE outbox (
    id UUID PRIMARY KEY,
    event_type TEXT NOT NULL,
    aggregate_id BIGINT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ
);
```

The order service writes both rows before committing.

```sql
BEGIN;

INSERT INTO orders (id, user_id, amount)
VALUES (123, 42, 1000);

INSERT INTO outbox (id, event_type, aggregate_id, payload)
VALUES (gen_random_uuid(), 'OrderCreated', 123, '{"order_id": 123}');

COMMIT;
```

If either insert fails, both roll back. If the service crashes just after `COMMIT`, the order and its event are already safe in PostgreSQL. **Kafka can still be offline at this point.**

## Publish the event

```text
Order service → PostgreSQL ┬─ orders
                           └─ outbox → Publisher → Kafka → Billing
```

### Polling publisher

A worker periodically reads pending events.

```sql
SELECT id, event_type, aggregate_id, payload
FROM outbox
WHERE published_at IS NULL
ORDER BY created_at, id
LIMIT 100
FOR UPDATE SKIP LOCKED;
```

1. Run the query inside a transaction. Other workers skip the rows it locks until the transaction ends.
2. Send each event to Kafka with its original `id` as `event_id`.
3. Wait for Kafka to acknowledge each message before setting its `published_at`. Commit the updates.

If Kafka is unavailable, roll back and retry later. Keep batches small because this approach holds database locks while waiting for Kafka.

### Change data capture (CDC)

A Debezium connector running in Kafka Connect reads committed changes from PostgreSQL’s write-ahead log (WAL) and forwards outbox inserts to Kafka.

CDC avoids repeated queries and can reduce publication delays. It requires operating a connector and monitoring how far it falls behind. The connector tracks its position in the log, so this approach can omit `published_at`.

## What if the publisher crashes?

Suppose Kafka accepts `OrderCreated` but the worker crashes before committing `published_at`. The row still looks pending, so the next worker sends the same event again.

With retries, this gives **at-least-once delivery**. Consumers must handle repeated event IDs safely, for example with a [[Transactional_Inbox | Transactional Inbox]].

## Clean up old events

For polling, delete only confirmed rows after the retention period. This example keeps seven days of published events and leaves pending rows untouched.

```sql
DELETE FROM outbox
WHERE published_at < now() - INTERVAL '7 days';
```

For CDC, base cleanup on confirmed connector progress and the recovery window you need.
