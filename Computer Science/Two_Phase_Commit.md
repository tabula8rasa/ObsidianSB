---
title: "Two-Phase Commit"
aliases:
  - "2PC"
  - "Two-Phase Commit Protocol"
tags:
  - architecture
  - distributed-systems
  - transactions
  - two-phase-commit
  - 2pc
  - backend
  - interview
---

# Two-Phase Commit

**Two-Phase Commit (2PC)** lets several databases agree on one outcome for a distributed transaction. Either all of them commit their changes or all of them roll back.

Suppose Alice transfers 100 dollars to Bob. Bank A must debit Alice’s account, and Bank B must credit Bob’s. If Bank A commits first and Bank B rejects the credit, Alice loses 100 dollars and Bob receives nothing.

## Who decides?

A single database could handle both updates in one local transaction. With two independent databases, each controls only its own part of the transfer.

| Role | Responsibility |
| --- | --- |
| Coordinator | Collects votes, records the final decision, and sends it to both banks. |
| Participants | Each bank prepares its local update and carries out the decision. |

Both databases must support preparing a transaction and recovering it after a restart. Each uses the same transfer ID, `tx-123`, to identify the operation.

## Phase 1. Prepare and vote

The coordinator asks both banks whether they can commit `tx-123`.

- Bank A checks Alice’s balance and prepares the debit.
- Bank B checks that Bob’s account can receive the credit and prepares the deposit.

Before voting `YES`, each bank saves enough information to recover its pending update after a crash. It keeps the necessary locks and enters the `PREPARED` state.

**A yes vote is a promise.** The bank can still commit or roll back, but it must wait for the decision. If Bob’s account is closed, Bank B can vote `NO` instead.

## Phase 2. Commit or abort

The coordinator collects the votes and records its decision in durable storage before sending it to either bank.

```mermaid
sequenceDiagram
    participant A as Bank A
    participant C as Coordinator
    participant B as Bank B
    C->>A: PREPARE tx-123
    C->>B: PREPARE tx-123
    A-->>C: YES
    alt Bank B accepts the credit
        B-->>C: YES
        Note over C: Record COMMIT
        C->>A: COMMIT
        C->>B: COMMIT
    else Bank B rejects the credit
        B-->>C: NO
        Note over C: Record ABORT
        C->>A: ROLLBACK
        C->>B: ROLLBACK
    end
    A-->>C: Acknowledge
    B-->>C: Acknowledge
```

Each bank completes its local transaction, releases its locks, and acknowledges the decision. The banks may finish at different times, but they must agree on the outcome.

## What if the coordinator crashes?

Suppose the coordinator records `COMMIT`, sends it to Bank A, and crashes before reaching Bank B. Alice’s debit has committed. Bank B still sees `PREPARED`.

If Bank B rolled back after a timeout, Bob would never receive the money. **Once the coordinator records a decision, it must keep that decision.** On recovery, it reads the log and sends `COMMIT` again.

| Failure | Safe response |
| --- | --- |
| A vote never arrives | The coordinator can abort before deciding to commit. |
| The coordinator becomes unreachable after a bank votes yes | The prepared bank waits until it can learn the outcome. |
| A prepared bank restarts | It restores the pending transaction and asks for the decision. |
| An acknowledgement is lost | The coordinator resends the decision. The bank recognizes `tx-123` and acknowledges it without applying the transfer twice. |

## When is 2PC a good fit?

Use 2PC when several resources must commit together and all support the protocol. The same approach can coordinate a trip booking if each reservation system can prepare its part and wait for a shared decision.

![[Pasted image 20260712201848.png]]

The main cost is **blocking**. While Bank B waits, another transaction that needs the same locked account row may also have to wait. A timeout can end the voting phase, but it cannot release a prepared bank from its promise.

## Further reading

[Berkeley CS 186 on distributed transactions](https://cs186berkeley.net/notes/note16/) · [PostgreSQL prepared transactions and locks](https://www.postgresql.org/docs/current/sql-prepare-transaction.html)
