---
title: "Saga Pattern"
aliases:
  - "Saga"
  - "Distributed Transactions with Sagas"
tags:
  - architecture
  - microservices
  - distributed-systems
  - saga
  - backend
  - interview
---

# Saga Pattern

A **saga** breaks a business operation into a sequence of local transactions. Each service commits its own changes. If the workflow cannot finish, the services run **compensating transactions** to undo the effects of completed steps.

Suppose a customer orders the last phone in stock. Inventory reserves it, then the bank declines the payment. How does the phone become available again if Inventory has already committed its transaction?

## What happens to the order?

Follow order `ord_777` through checkout. Each service owns its own database.

| Step | What the service commits | How to compensate |
| --- | --- | --- |
| 1. Orders | Create a pending order. | Mark the order as cancelled. |
| 2. Inventory | Reserve one phone for this order. | Release that reservation. |
| 3. Payments | Record a successful charge. | Issue a refund and record it. |
| 4. Delivery | Book a shipment. | Cancel the booking before dispatch. |
| 5. Orders | Confirm the order. | This ends the checkout saga. |

If the bank declines the payment at step 3, only the first two steps need compensation.

```text
Create order → Reserve phone → Payment declined
                                      ↓
Cancel order ← Release reservation ←──┘
```

If the charge succeeds but Delivery rejects the booking, the saga must also refund the customer. The original charge stays in the payment history alongside the refund. **A compensation is a new transaction.**

Some actions have no useful compensation. A customer cannot unread an email, so send the order confirmation only after checkout succeeds.

## What can other users see?

While payment is pending, another customer may see the phone as unavailable. The reservation is already visible even though checkout could still fail.

This is where **eventual consistency** matters. The first customer sees `PAYMENT_PENDING` until the outcome is known. If the payment fails and compensation succeeds, the order becomes `CANCELLED` and the phone returns to stock.

Release the reservation for `ord_777` specifically. Restoring an earlier stock count could overwrite another customer’s purchase.

## Who decides what happens next?

### Choreography

Each service reacts to events. An **event** reports something that already happened, such as `InventoryReserved`.

```mermaid
sequenceDiagram
    participant O as Orders
    participant I as Inventory
    participant P as Payments
    participant D as Delivery
    O->>I: OrderCreated
    I->>P: InventoryReserved
    alt Payment succeeds
        P->>D: PaymentCharged
        D->>O: DeliveryCreated
        O->>O: Confirm order
    else Payment declined
        P->>I: PaymentDeclined
        I->>O: InventoryReleased
        O->>O: Cancel order
    end
```

The arrows show who reacts to each event. A message broker can carry the events between services. Each handler is small, but tracing a failed checkout means following the chain across services.

> [!example]- Choreography through a message broker
> ![[Pasted image 20260712210345.png]]
> ![[Pasted image 20260712210832.png]]

### Orchestration

An **orchestrator** tracks the workflow and sends commands. A **command** asks a service to do something, such as `ReserveInventory`. Inventory still decides whether enough stock is available.

The orchestrator can choose the next command from the current step and the result. This example shows the decision after Inventory has reserved the phone.

```python
def next_command(payment_result):
    if payment_result == "charged":
        return "BookShipment"
    if payment_result == "declined":
        return "ReleaseInventory"
    return "CheckPaymentStatus"
```

After `InventoryReleased`, the orchestrator tells Orders to cancel. Keeping these decisions together makes branching workflows easier to follow. The orchestrator also needs durable state so it can resume after a restart.

> [!example]- Orchestration through a message broker
> ![[Pasted image 20260712210719.png]]
> ![[Pasted image 20260712210806.png]]

Choose choreography for a short chain of independent reactions. For this checkout, orchestration makes it easier to see whether a refund is still pending and who should retry it.

## What if a service stops responding?

**A timeout leaves the payment outcome unknown.** The bank may have charged the customer just before the connection failed. Check the original payment attempt before deciding whether to continue or compensate.

| Situation | Next action |
| --- | --- |
| The bank declines the charge | Release the reservation and cancel the order. |
| The payment response times out | Query the provider using the original payment reference. Keep the order pending until the outcome is known. |
| Delivery rejects the booking after payment | Refund the charge, release the reservation, and cancel the order. |
| The refund fails temporarily | Keep the saga in `COMPENSATING` and retry with the same refund key. |
| Retries are exhausted | Record the failed step, alert an operator, and keep enough information to resume safely. |

### Resume after a restart

An orchestrator can store a row like this for each checkout.

```json
{
  "saga_id": "saga_123",
  "order_id": "ord_777",
  "status": "COMPENSATING",
  "current_step": "refund_payment",
  "payment_id": "pay_456",
  "idempotency_key": "saga_123:refund_payment"
}
```

The `saga_id` links the entire checkout. The idempotency key identifies one operation across retries. Reuse it when retrying the refund with a provider that supports idempotency. Give the charge a different key.

For message-driven steps, two patterns help services recover safely.

- [[Transactional_Outbox|Transactional Outbox]] saves the state change and the outgoing command or event together.
- [[Transactional_Inbox|Transactional Inbox]] records the incoming message ID alongside its local effect so a duplicate cannot apply it twice.

## When should you use a saga?

Sagas were originally designed for long-lived transactions. Splitting the work lets each transaction release its database locks while the broader workflow continues.

> [!example]- Long-lived transactions and their compensations
> ![[Pasted image 20260712203541.png]]
> ![[Pasted image 20260712204623.png]]

| Question | Two-phase commit (2PC) | Saga |
| --- | --- | --- |
| When do changes commit? | Participants wait for a shared decision. | Each step commits locally. |
| How does failure affect earlier work? | An abort rolls back prepared changes. | Compensations address changes already committed. |
| What can delay other work? | Prepared transactions can hold locks while waiting. | Business reservations can remain active while recovery runs. |

Use one local transaction when a single database owns all the changes. Consider [[Two_Phase_Commit_2PC|Two-Phase Commit]] when all participants support it and must agree on one atomic outcome. Choose a saga when intermediate states are acceptable and the business has a recovery plan for each completed step.
