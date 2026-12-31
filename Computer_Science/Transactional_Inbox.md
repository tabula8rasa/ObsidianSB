---
title: "Transactional Inbox"
aliases:
  - "Transactional Inbox Pattern"
  - "Inbox Pattern"
tags:
  - distributed-systems
  - transactions
  - microservices
  - postgresql
---

# Transactional Inbox

**Transactional Inbox** records an incoming event’s ID and applies its business change in one database transaction. If Billing receives the same `OrderCreated` event twice, it creates just one invoice for order `123`.

```text
Order service → Outbox → Kafka → Billing → PostgreSQL
                                            ├─ inbox
                                            └─ invoices
```

## Why might Billing see the same event twice?

The [[Transactional_Outbox|outbox publisher]] can send an event twice if it crashes after Kafka accepts the message. Billing can also receive the same message again after a restart.

Kafka tracks a consumer’s progress using an **offset**. Committing the offset tells Kafka where the consumer should resume. Without an inbox, either order of operations leaves a gap.

| First operation | When Billing crashes | Result |
| --- | --- | --- |
| Commit the offset | Before saving the invoice | Billing skips the order on restart. |
| Save the invoice | Before committing the offset | Billing may create a second invoice on restart. |

The inbox makes the second sequence safe to retry.

## Save the event ID and invoice together

Create an `inbox` table in the same PostgreSQL database as `invoices`.

```sql
CREATE TABLE inbox (
    consumer_name TEXT NOT NULL,
    event_id UUID NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (consumer_name, event_id)
);
```

Every Billing worker uses the same consumer name. A separate handler, such as Analytics, can process the same event independently.

Use the **original event ID** from the publisher. Order `123` can have several events, so its order ID alone cannot identify a duplicate.

## Process a delivery

Suppose Billing receives this message from Kafka.

```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "event_type": "OrderCreated",
  "order_id": 123
}
```

The query below assumes that `invoices` generates its own invoice ID.

```sql
BEGIN;

WITH accepted AS (
    INSERT INTO inbox (consumer_name, event_id)
    VALUES ('billing', '550e8400-e29b-41d4-a716-446655440000')
    ON CONFLICT DO NOTHING
    RETURNING event_id
)
INSERT INTO invoices (order_id, status)
SELECT 123, 'pending'
FROM accepted;

COMMIT;
```

- **First delivery.** The inbox insert returns one row, so the second insert creates one invoice.
- **Duplicate delivery.** The primary key already exists. The inbox insert returns zero rows, so the second insert creates nothing.

The primary key also handles two workers racing to process the same event. A separate check before inserting would let both workers see an empty inbox.

## What if Billing crashes?

Process messages in order within each Kafka partition and disable automatic offset commits. **Commit the offset only after PostgreSQL commits**, including when the event was a duplicate.

| When Billing stops | What happens on retry |
| --- | --- |
| Before the database commit | Both inserts roll back. The next attempt can create the invoice. |
| After the database commit but before the offset commit | The invoice already exists. The inbox blocks a second insert. |

This makes Billing **idempotent** for that event. Repeating it leaves the same database state as processing it once.

An external payment request falls outside this transaction. If Billing also charges a card, use a stable idempotency key with a payment provider that supports it.

## Clean up old events

Keep inbox rows for as long as an event might be replayed, including manual replays. Once a row is gone, Billing treats that event as new.

For example, if all retries and replays occur within 30 days, older records can be removed.

```sql
DELETE FROM inbox
WHERE consumer_name = 'billing'
  AND processed_at < now() - INTERVAL '30 days';
```
