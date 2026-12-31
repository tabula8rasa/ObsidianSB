---
title: "Optimistic Locking in MongoDB"
aliases:
  - "MongoDB Optimistic Concurrency Control"
  - "Compare-and-Set in MongoDB"
tags:
  - mongodb
  - concurrency
  - optimistic-locking
---

# Optimistic Locking in MongoDB

**Optimistic locking** prevents a client from overwriting changes made since it read a document. The client reads the document without reserving it and includes the version it saw in the update filter.

## Two clients read the same account

Clients A and B both read this document from the `accounts` collection.

```js
{
  _id: 1,
  balance: 100,
  version: 5
}
```

Both clients start their calculations with the same values.

```text
balance = 100
version = 5
```

Client A wants to set the balance to `80`. Client B wants to set it to `50`. If both updates filtered only on `_id`, the second write could silently overwrite the first.

```text
Client A                    Client B
   │                           │
   ├── READ version = 5        ├── READ version = 5
   │                           │
   ├── UPDATE version = 5      │
   │       ↓                   │
   │    version = 6            │
   │                           │
   │                           ├── UPDATE version = 5
   │                           │
   │                           └── FAIL
   │                               matchedCount = 0
```

### Client A writes first

Client A includes `version: 5` in the filter. MongoDB checks the filter, sets the balance, and increments the version in one atomic operation on the document.

```js
db.accounts.updateOne(
  {
    _id: 1,
    version: 5
  },
  {
    $set: {
      balance: 80
    },
    $inc: {
      version: 1
    }
  }
)
```

The account now holds the following values.

```text
{
  _id: 1,
  balance: 80,
  version: 6
}
```

### Client B detects a conflict

Client B still expects version `5` and submits its own update.

```js
db.accounts.updateOne(
  {
    _id: 1,
    version: 5
  },
  {
    $set: {
      balance: 50
    },
    $inc: {
      version: 1
    }
  }
)
```

The account now has version `6`, so the filter matches no document. The update result includes these counts.

```text
matchedCount: 0
modifiedCount: 0
```

**Check `matchedCount` before treating the write as successful.** Here, the balance stays at `80`. A zero count can also mean the account was deleted. Client B can report the conflict or read the account again and recalculate if the operation still makes sense.

## Why the version check works

The strategy is optimistic because it assumes conflicts are rare. The application does its work without holding a lock between the read and the write.

```text
READ
↓
Application computes the new value
↓
UPDATE with a version check
```

The write follows the **compare-and-set** rule. Apply the change only if the document still has the version the client read.

```text
IF version == expectedVersion
    UPDATE
ELSE
    CONFLICT
```

MongoDB leaves application-level versioning to the application. Initialize the `version` field when creating a document. Every writer that changes protected data must increment `version` in the same operation. Otherwise, a later writer can miss that change.

## When to compare the balance directly

If only the current balance matters, the filter can check that value directly. This independent example starts from the original balance of `100`.

```js
db.accounts.updateOne(
  {
    _id: 1,
    balance: 100
  },
  {
    $set: {
      balance: 80
    }
  }
)
```

This update succeeds only if the balance still equals `100`. It cannot detect changes to other fields or a balance that went from `100` to `80` and back to `100`.

Use a version field when several clients read, compute, and update the same document, especially when the calculation depends on multiple fields. This approach works well when lost updates are unacceptable, conflicts are rare, and a single atomic write covers the change without a multi-document transaction.

For more examples of update filters and operators, see [[MongoDB_Architecture_And_CRUD|MongoDB architecture and CRUD operations]].
