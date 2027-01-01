---
title: "SQL Transaction Error Handling"
aliases:
  - "Handling Transaction Failures"
  - "Transaction Retries and Idempotency"
tags:
  - sql
  - databases
  - transactions
  - error-handling
---

# SQL Transaction Error Handling

Choose a response to a transaction failure by asking three questions. **Is it safe to retry? Can the user correct the input? Does the operations team need an alert?** A single failure can require several responses.

Suppose a customer places an order. One transaction creates the order, adds its line items and deducts inventory. The database connection drops for a few seconds. If the transaction rolled back, a retry can complete the purchase. If the commit succeeded and only the response was lost, repeating the purchase could create a second order.

## 1. Decide whether a retry is safe

A brief network outage, database restart, unavailable server or timeout can interrupt an otherwise valid transaction. Determine the outcome before repeating the work.

| What the application knows | Next step |
| --- | --- |
| The database aborted the transaction because of a transient conflict | Start a new transaction and repeat the entire operation, including the reads that informed its decisions. |
| The request timed out and the commit outcome is unknown | Look up the original request or retry through a mechanism that prevents duplicate effects. |
| The database rejected an invalid value | Identify the failed constraint and explain how to correct the input. |
| An unexpected exception or service failure interrupted the operation | Log the context, check any external effects and alert the team when appropriate. |

A deadlock or a serialization failure can require a fresh transaction even if the connection is healthy. See [[SQL_Transaction_Isolation|transaction isolation]] for how concurrent activity can invalidate earlier decisions.

## 2. Give an overloaded server time to recover

During a sale, thousands of customers may place orders at once. As database response times grow, more requests time out. Retrying immediately after every timeout can add enough load to prolong the outage.

**Exponential backoff** increases the delay after each failed attempt. For example, cap the delay at ten seconds.

| Failed attempt | Wait before trying again |
| ---: | ---: |
| 1 | 1 second |
| 2 | 2 seconds |
| 3 | 4 seconds |
| 4 | 8 seconds |
| 5 and later | 10 seconds |

Set a separate limit on the number of attempts or total elapsed time. Monitor repeated timeouts even if retries eventually succeed.

## 3. Give each logical request a stable identity

An operation is **idempotent** when repeating the same request has the same intended effect as completing it once. For order creation, generate a universally unique identifier (UUID) on the client before the first write. Reuse it for every attempt to place that order.

```text
order_id = 550e8400-e29b-41d4-a716-446655440000
```

1. The client submits the order with this ID.
2. The server saves the order and commits. A network failure prevents the confirmation from reaching the client.
3. The client sends the same request with the same ID.
4. A unique constraint on `order_id` detects the duplicate. The application can handle the uniqueness error or return the existing order after checking that the request matches.

If the database generates a fresh ID on each insert and the client has no stable request identifier, the second attempt can create another order. A separate unique request key also works if the database needs to generate its own order IDs.

Use a uniqueness check enforced by the database or an appropriate [[PostgreSQL_Upsert|upsert]]. Ensure that replaying the request also skips duplicate line items and inventory deductions. Apply the same principle to repeated payments and application submissions.

## 4. Explain what the user can correct

A constraint violation can tell you precisely what went wrong. Inspect the database error code and the affected constraint, then show an actionable message. A generic `500 Internal Server Error` gives the user no way to fix the input.

| Situation | Database signal | Message to the user |
| --- | --- | --- |
| The product code `A-100` is already in use | `UNIQUE constraint violation` | A product with this code already exists. Enter a different code. |
| Another employee deleted the selected category | `FOREIGN KEY violation` | The selected category no longer exists. Refresh the list and try again. |
| The user entered `-5` as the quantity | `CHECK` constraint violation | Quantity cannot be negative. |

The same approach applies to a username that is already taken or a negative price. Repeating the unchanged input will usually fail again. Distinguish an actual conflict with another product's code from a replay of an already successful order request.

## 5. Record enough context to investigate

Log unexpected exceptions, deadlocks, integration errors, serialization failures, database timeouts and business logic failures. Send events to monitoring so the team can track frequency, investigate patterns and alert on persistent or severe failures.

### Payment service timeout

An application creates an order, reserves inventory and calls a payment service. The service fails to respond for 30 seconds. The application rolls back its database transaction.

> [!warning] Check the payment outcome
> Rolling back the database transaction cannot undo a payment already processed by another service. Reconcile the payment status or use the payment service's idempotency mechanism before submitting another charge.

Once a retry is safe, the user can see a short message.

> We couldn't complete the operation. Please try again later.

For the operations team, record enough information to reconstruct the sequence of events.

- The relevant user identifier and `order_id`
- Product identifiers for the items in the order
- Request duration and the step that failed
- The external service's error message, with sensitive data removed

### Deadlock during concurrent updates

Two workers update the same rows in opposite order. Each holds a lock the other needs. The database breaks the deadlock by aborting one transaction.

If a bounded retry cannot complete the operation, tell the user what to do next.

> This operation is temporarily unavailable. Please try again.

Record which transactions conflicted, which tables were involved and how often the deadlock occurs. The team can then compare the sequence of updates across workers and investigate recurring conflicts.

## Choose a response

- **Transient failure with a confirmed rollback** — retry the whole transaction with a delay. Monitor recurring failures.
- **Overload** — increase the pause between attempts and stop at a defined limit.
- **Unknown outcome or duplicate risk** — recover the original result using the same request identifier before repeating any side effect.
- **Invalid input** — explain the specific correction and wait for changed input.
- **Unexpected system failure** — preserve diagnostic context, send a monitoring event and alert the team as needed.
