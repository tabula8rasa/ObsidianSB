---
title: "12. Inside the Advanced gRPC UserService"
aliases:
  - "Advanced gRPC UserService Architecture"
  - "UserService in Python"
tags:
  - grpc
  - python
  - asyncio
  - protobuf
---

# 12. Inside the Advanced gRPC UserService

Trace how one Python service handles [[05_gRPC_Streaming_Patterns|all four RPC patterns]] at once. When a client uploads users `100`, `101`, and `102`, each active watcher can see the individual updates before the uploader receives its batch summary.

## Service contract and state

The contract in `protos/demo/users/v1/users.proto` uses `stream` to mark each direction that can carry multiple messages.

```proto
service UserService {
  rpc GetUser(GetUserRequest)
      returns (GetUserResponse);

  rpc WatchUsers(WatchUsersRequest)
      returns (stream UserEvent);

  rpc UploadUsers(stream User)
      returns (UploadUsersResponse);

  rpc SyncUsers(stream UserCommand)
      returns (stream UserEvent);
}
```

The server registers a single `UserService` instance. Its handlers share four fields.

| Field | Purpose |
| --- | --- |
| `_users` | In-memory dictionary keyed by user ID, initially containing Alice with ID `1` |
| `_lock` | An `asyncio.Lock` protecting access to the dictionary |
| `_subscribers` | A set of queues, one for each active `WatchUsers` call |
| `_sequence` | A counter assigning sequence numbers to new events |

## How the handlers interact

### GetUser returns one record

The unary handler looks up the requested ID under the lock.

```text
GetUserRequest(user_id)
        ↓
lookup in _users
        ├── missing → await context.abort(NOT_FOUND, ...)
        └── present → GetUserResponse(user=user)
```

### WatchUsers subscribes to updates

Each server-streaming call creates its own [[10_gRPC_Queues_And_Shared_State|subscriber queue]].

```python
queue = asyncio.Queue()
self._subscribers.add(queue)
```

With `include_existing=True`, the handler first copies the current users under the lock and yields a snapshot event for each. It then waits for new events.

```python
while True:
    event = await queue.get()
    yield event
```

An empty queue suspends just this watcher. When the call ends, the handler removes the queue in a `finally` block.

The `_publish` method takes a snapshot of the subscriber set and sends the same event to every queue in it.

```python
for queue in tuple(self._subscribers):
    await queue.put(event)
```

### UploadUsers summarizes a finite batch

The client-streaming handler stores each user and publishes an update as soon as it processes that user. It returns **one summary** when the request iterator finishes.

```text
User 100 → store → create UserEvent → _publish → active watchers
User 101 → store → create UserEvent → _publish → active watchers
User 102 → store → create UserEvent → _publish → active watchers
end of requests
    ↓
UploadUsersResponse(accepted=3, user_ids=[100, 101, 102])
```

Each event has type `USER_EVENT_TYPE_CREATED_OR_UPDATED`. The response field is `user_ids`. The client prints it under the label `ids=`.

### SyncUsers streams in both directions

Each bidirectional call owns a local `outgoing` queue. Two tasks feed it.

- `reader_task` reads each `UserCommand`, stores the user, and creates an update event.
- `heartbeat_task` produces a heartbeat every five seconds while the request stream stays open.

The main handler sends queued events back to this client.

```python
event = await outgoing.get()
yield event
```

A user update travels along two paths. A heartbeat goes only to the client on this call.

```text
UserCommand → store user → create UserEvent
                            ├── outgoing → same SyncUsers client
                            └── _publish → all WatchUsers clients

heartbeat ────────────────────► outgoing → same SyncUsers client
```

Why use separate tasks? Consider this sequential version.

```python
await read_client_stream()
await produce_heartbeats()
```

The second line waits for the request stream to end. With the example's infinite generator, it would never start. The server uses `asyncio.create_task(...)` for both coroutines so heartbeats can continue during gaps between commands. When the handler exits, it cancels and awaits both tasks.

## One channel and four client tasks

Follow the [[Code_examples/grpc_advanced/README|project setup]] to install dependencies and generate the Python modules. The checked-in `src/app/client.py` enables only `watch_users_forever`. To run the full example in a working copy, uncomment the other three calls inside `run()` so the block reads as follows.

```python
await asyncio.gather(
    unary_forever(stub),
    watch_users_forever(stub),
    upload_batches_forever(stub),
    bidi_forever(stub),
)
```

The tasks share one channel and one `UserServiceStub`. Each controls the lifetime of its own calls.

```text
                  CLIENT
         one channel and one stub
                     │
       ┌─────────────┼─────────────┬──────────────┐
    GetUser      WatchUsers   UploadUsers     SyncUsers
     polling      subscription   batches       commands
       │             │             │              │
=======│=============│=============│==============│====== gRPC
       └─────────────┴──────┬──────┴──────────────┘
                       UserService
                            │
          ┌─────────────────┴─────────────────┐
     shared state                         per call
     _users, _lock                        WatchUsers queue
     _subscribers, _sequence               SyncUsers outgoing
```

### Poll and subscribe

`unary_forever` starts a new RPC on each iteration. Meanwhile, `watch_users_forever` reads many events from a single long-lived call with `async for event in call`.

```text
GetUser(1) → response → sleep 4 s → new GetUser(1) → …
WatchUsers → snapshot → update → update → …
```

### Repeat finite uploads

The async generator `one_upload_batch(N)` yields three users and returns. Its completion [[08_gRPC_Stream_And_Connection_Shutdown|closes the request side]] of that RPC. After each successful response, `upload_batches_forever` advances the starting ID by three.

```text
User N → User N+1 → User N+2 → end of requests

batch 100–102 → response → sleep 5 s
batch 103–105 → response → sleep 5 s
…
```

### Keep a bidirectional call open

The async generator `bidi_commands()` yields a command every two seconds. The outer loop in `bidi_forever` can open another call after a gRPC error.

```text
bidi_commands() → UserCommand 1000 → 1001 → 1002 → … → server
server → acknowledgements and heartbeats → async for event in call
```

## Practice

Run `uv run grpc-server` and `uv run grpc-client` in separate terminals from the project directory with all four tasks enabled. Wait for the first upload and a heartbeat, then stop each process with `Ctrl+C`.

Look for the first batch summary in the client output.

```text
[CLIENT STREAM <-] accepted= 3 ids= [100, 101, 102]
```

Check the `[SERVER STREAM]` lines for those three IDs. Then find user `1000` in both `[BIDI <-]` and `[SERVER STREAM]`. The same update carries the same sequence number on both paths. The heartbeat appears only on `[BIDI <-]`. Output from concurrent tasks can interleave.

## Design limits

- HTTP/2 can carry multiple RPC streams on one TCP connection. Sending another message requires no new connection.
- AsyncIO lets unary calls progress alongside long-lived streams. Queues separate producers from consumers, but an unbounded queue can grow when a watcher falls behind.
- Long-lived bidirectional calls need explicit cancellation, cleanup, and reconnection behavior.
- The dictionary and subscriber set live in one process. Replicas that share users and broadcasts need shared storage and a way to distribute events, such as a broker.

---

[[11_gRPC_Interview_Questions|← Previous (11)]] · [[00_gRPC_Index|Course index]]
