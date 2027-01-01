---
title: "10. gRPC Queues and Shared State"
aliases:
  - "gRPC Subscribers and Backpressure"
  - "AsyncIO Queues and Locks in gRPC"
tags:
  - grpc
  - python
  - asyncio
---

# 10. gRPC Queues and Shared State

Give each `WatchUsers` call its own queue so that every subscriber can receive every event. Use a shared lock when several tasks need exclusive access to the same in-memory state.

## Wait for the next item

An `asyncio.Queue` stores items in **first-in, first-out (FIFO)** order. Reading an item removes it.

```text
Producer        Queue        Consumer
put(A)          [A]
put(B)          [A, B]
                [B]          get() → A
```

```python
item = await queue.get()
```

If the queue contains an item, `get()` returns the oldest one immediately. If it is empty, the current task suspends until a producer adds an item. The [[06_gRPC_AsyncIO_And_Concurrency|event loop]] can run other tasks in the meantime.

A polling loop like this can monopolize the event loop. Testing the queue object itself also tells you nothing about its contents.

```python
while True:
    if queue:
        ...
```

Wait for the event directly.

```python
event = await queue.get()
```

## Apply backpressure

On an unbounded queue, `await queue.put(event)` normally completes immediately. Set a capacity to limit the backlog.

```python
queue = asyncio.Queue(maxsize=1000)
await queue.put(event)
```

When all 1,000 slots are occupied, the producer waits for space. This is **backpressure**. If the caller must act immediately, use the nonblocking methods.

| Operation | Failure condition | Exception |
| --- | --- | --- |
| `queue.put_nowait(item)` | Full queue | `asyncio.QueueFull` |
| `queue.get_nowait()` | Empty queue | `asyncio.QueueEmpty` |

## Broadcast to subscribers

A single worker queue distributes items among consumers. With three workers, the deliveries might look like this.

```text
Event 1 → A
Event 2 → B
Event 3 → C
```

For a broadcast, the publisher places the same event into each subscriber's queue.

```text
Event 1 → Queue A → A
        → Queue B → B
        → Queue C → C
```

Each invocation of the `WatchUsers` handler creates a local queue and registers it in the shared set.

```python
queue = asyncio.Queue()
self._subscribers.add(queue)
try:
    while True:
        event = await queue.get()
        yield event
finally:
    self._subscribers.discard(queue)
```

The runtime associates each handler invocation with a remote procedure call (RPC), its HTTP/2 stream, and its client. A `yield` from handler A therefore sends a message on stream A. The `finally` block prevents the publisher from filling an abandoned queue after a disconnect.

Subscribers can read at different speeds. A slow subscriber can accumulate an unbounded backlog. If the publisher awaits each bounded queue in turn, one full queue can delay delivery to everyone. Choose whether to slow the publisher, drop selected events, disconnect slow consumers, or use an external broker with replay from a durable log.

## Protect shared state

Create an `asyncio.Lock` once on the shared service instance.

```python
self._lock = asyncio.Lock()
```

Tasks on the same event loop that acquire this lock enter the protected section one at a time.

```python
async with self._lock:
    self._users[user.id] = user
```

Each process has a separate lock. Two replicas writing to the same PostgreSQL database must coordinate through database transactions, multiversion concurrency control (MVCC), row or table locks, and constraints. The isolation level determines which changes a transaction can see and which concurrency anomalies are possible.

If another task might mutate a shared Protobuf message, make an independent copy when you need one.

```python
copy = User()
copy.CopyFrom(user)
```

Constructing a response with a nested message usually needs no separate copy step.

```python
GetUserResponse(user=user)
```

## Practice

Open two `WatchUsers` streams in the [[12_gRPC_Advanced_UserService|UserService example]]. Upload one new user and check that both clients receive the update. Close one stream, then upload another user. Verify that only one queue remains in `self._subscribers` and the remaining client receives the new event.

---

[[09_gRPC_Context_And_Errors|← Previous (09)]] · [[00_gRPC_Index|Course index]] · [[11_gRPC_Interview_Questions|Next (11) →]]
