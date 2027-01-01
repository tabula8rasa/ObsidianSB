---
title: "06. gRPC AsyncIO and Concurrency"
aliases:
  - "Concurrency with grpc.aio"
tags:
  - grpc
  - python
  - asyncio
---

# 06. gRPC AsyncIO and Concurrency

Use `grpc.aio` to keep other remote procedure calls (RPCs) moving while a handler waits. For example, a server can send heartbeats while it waits for the next client command.

## How the event loop schedules work

`grpc.aio` integrates gRPC with Python’s `asyncio` event loop. The loop schedules asynchronous handlers as tasks, so each RPC can run without a dedicated Python thread. The native gRPC runtime may still use internal threads.

```python
async def foo():
    ...
```

Calling this function creates a coroutine object.

```python
coro = foo()
```

To run the coroutine in the current task, await it.

```python
await coro
```

Alternatively, schedule a fresh coroutine as a separate task.

```python
coro = foo()
task = asyncio.create_task(coro)
```

### When a task suspends

```python
result = await operation()
```

The current coroutine must wait for `operation()` to finish. If the operation is waiting for input, output, or a timer, the task can suspend and let the loop run other ready tasks. An `await` on an already available result can complete immediately. Waiting this way leaves the process running and need not block the operating system thread.

## What blocks the event loop

This handler blocks the event loop thread for ten seconds. Other tasks on that loop must wait too.

```python
async def handler(request, context):
    time.sleep(10)
```

With an asynchronous timer, only the sleeping task has to wait.

```python
async def handler(request, context):
    await asyncio.sleep(10)
```

A long computation also occupies the event loop thread until it finishes.

```python
async def handler():
    huge_cpu_loop()
```

Move CPU-intensive work to a process pool, a separate worker, or another service. A native implementation can also help if it runs the work off the event loop thread.

## Run four calls concurrently

`asyncio.gather` schedules the four coroutines together and waits for their results. Each uses one of the [[05_gRPC_Streaming_Patterns|four RPC patterns]].

```python
await asyncio.gather(
    unary_forever(stub),
    watch_users_forever(stub),
    upload_batches_forever(stub),
    bidi_forever(stub),
)
```

The [[12_gRPC_Advanced_UserService|example client]] enables only the watcher by default. In a working copy of `src/app/client.py`, uncomment the other three calls inside `asyncio.gather()` to match the example above. All four tasks can then be waiting at once.

| Task | Call | Waiting for |
| --- | --- | --- |
| A | Unary lookup | An RPC response |
| B | Server stream | The next event while the server waits at `await queue.get()` |
| C | Batch upload | The timer in `await asyncio.sleep(0.6)` |
| D | Bidirectional stream | The next event |

When all four tasks are suspended, the loop can wait for network activity, a timer, or a queue notification. It resumes a task when that task is ready.

## Read commands and send heartbeats independently

A bidirectional handler reads the client’s request stream with an asynchronous iterator.

```python
async for request in request_iterator:
    ...
```

If the next message has yet to arrive, the reader task suspends. With sequential calls, heartbeat production starts only after the reader finishes.

```python
await read_client_stream()
await produce_heartbeats()
```

A long-lived stream may keep the reader busy for the entire call. Schedule the reader and heartbeat producer separately so they can make progress independently.

```python
reader_task = asyncio.create_task(
    read_client_stream()
)

heartbeat_task = asyncio.create_task(
    produce_heartbeats()
)
```

```text
Client → read_client_stream() → outgoing queue → main handler → yield → client
         produce_heartbeats() ↗
```

The reader can enqueue responses to client commands. The producer adds heartbeats to the same queue, and the main handler yields whichever item becomes available next.

### Clean up when the call ends

In the handler’s `finally` block, request cancellation and wait for both tasks to finish. This prevents background tasks from lingering when the event loop shuts down.

```python
reader_task.cancel()
heartbeat_task.cancel()

await asyncio.gather(
    reader_task,
    heartbeat_task,
    return_exceptions=True,
)
```

## Practice

Suppose the client pauses for ten seconds between commands. Predict what happens to heartbeats if the reader waits for a message, then compare that with calling `time.sleep(10)` in the reader.

**Check.** An asynchronous read leaves the producer free to run. Blocking the loop delays both the producer and the handler that sends heartbeats. **AsyncIO provides concurrency during waits.** CPU-bound work needs a separate execution strategy.

---

[[05_gRPC_Streaming_Patterns|← Previous (05)]] · [[00_gRPC_Index|Course index]] · [[07_gRPC_HTTP2_And_TCP|Next (07) →]]
