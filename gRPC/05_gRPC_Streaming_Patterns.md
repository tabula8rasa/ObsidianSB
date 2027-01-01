---
title: "05. gRPC Streaming Patterns"
aliases:
  - "Four Types of gRPC Calls"
tags:
  - grpc
  - python
  - streaming
---

# 05. gRPC Streaming Patterns

Choose a remote procedure call (RPC) pattern by deciding which side sends a sequence of messages. In a `.proto` method, `stream` on the request type lets the client send a sequence, and `stream` on the response type lets the server do the same.

| Pattern | Python client | Python server | Typical use |
| --- | --- | --- | --- |
| Unary | `await stub.X(req)` | `return response` | Lookups and ordinary create, read, update, or delete operations |
| Client streaming | `await stub.X(async_iter)` | `async for`, then `return` | Batch upload |
| Server streaming | `call = stub.X(req)`, then `async for` | `yield` | Subscription |
| Bidirectional streaming | `call = stub.X(async_iter)`, then `async for` | `async for` and `yield` | Real-time synchronization |

## 1. Unary lookup

`GetUser` takes one request and returns one response.

```proto
rpc GetUser(GetUserRequest)
    returns (GetUserResponse);
```

The client awaits the result.

```python
response = await stub.GetUser(request)
```

The server returns the response directly.

```python
async def GetUser(self, request, context):
    return response
```

```text
CLIENT                       SERVER

request ───────────────────►
        ◄────────────────── response
```

## 2. Client streaming for a batch upload

`UploadUsers` accepts a stream of users and returns one summary.

```proto
rpc UploadUsers(stream User)
    returns (UploadUsersResponse);
```

The client supplies an asynchronous generator that ends after the third user.

```python
async def users():
    yield User(id=1)
    yield User(id=2)
    yield User(id=3)

response = await stub.UploadUsers(users())
```

The server consumes the entire batch before returning the summary.

```python
async def UploadUsers(
    self,
    request_iterator,
    context,
):
    async for user in request_iterator:
        ...

    return UploadUsersResponse(...)
```

```text
CLIENT                       SERVER

User 1 ────────────────────►
User 2 ────────────────────►
User 3 ────────────────────►
END REQUEST STREAM ────────►

       ◄─────────────────── summary response
```

**This handler needs a finite request stream.** If the client keeps sending users forever, the loop never reaches `return`. For continuous uploads, send a series of finite batches or use bidirectional streaming.

## 3. Server streaming for a subscription

`WatchUsers` takes one request and pushes events as they arrive. Watch APIs and subscriptions use this pattern.

```proto
rpc WatchUsers(WatchUsersRequest)
    returns (stream UserEvent);
```

The client iterates over the call to receive each event.

```python
call = stub.WatchUsers(request)

async for event in call:
    print(event)
```

The server waits for the next event in its queue, then yields it to gRPC.

```python
async def WatchUsers(self, request, context):
    while True:
        event = await queue.get()
        yield event
```

```text
CLIENT                       SERVER

request ───────────────────►

       ◄─────────────────── event 1
       ◄─────────────────── event 2
       ◄─────────────────── event 3
       ◄─────────────────── ...
```

## 4. Bidirectional streaming for synchronization

`SyncUsers` lets the client send commands while the server sends events. The two directions operate independently, so a command can produce several events or none.

```proto
rpc SyncUsers(stream UserCommand)
    returns (stream UserEvent);
```

The client passes an outgoing command stream and reads incoming events from the same call.

```python
call = stub.SyncUsers(commands())

async for event in call:
    ...
```

```text
CLIENT                       SERVER

command 1 ─────────────────►
command 2 ─────────────────►

        ◄────────────────── event A
        ◄────────────────── heartbeat

command 3 ─────────────────►

        ◄────────────────── event B
```

The server can send a heartbeat even when the client has no new command. See [[06_gRPC_AsyncIO_And_Concurrency|AsyncIO and concurrency]] for a way to schedule both activities.

## How Python produces a stream

An `async def` function containing `yield` is an **asynchronous generator function**.

```python
async def messages():
    await asyncio.sleep(1)
    yield Message(...)
```

Calling it returns an asynchronous iterator.

```python
generator = messages()
```

```python
async for message in generator:
    ...
```

The loop repeatedly awaits `generator.__anext__()` until the iterator signals completion. Here the first message arrives after a one-second wait.

## What travels over the connection

Each server-side `yield` supplies one response message to gRPC.

```python
yield UserEvent(...)
```

```text
1 gRPC message ≠ 1 TCP packet
```

gRPC framing defines message boundaries. Transmission Control Protocol (TCP) carries a byte stream, and one connection can carry several HTTP/2 streams. A server streaming 1,000 responses in one call uses the following arrangement on the response side.

```text
1 RPC
1 HTTP/2 stream
1000 gRPC messages
```

## Practice

Trace `UploadUsers` if the client yields three users and then waits indefinitely. When does the client receive the summary?

**Check.** The server waits for another user. Once the generator finishes normally, the loop ends and the server can return the summary.

---

[[04_gRPC_Python_Client|← Previous (04)]] · [[00_gRPC_Index|Course index]] · [[06_gRPC_AsyncIO_And_Concurrency|Next (06) →]]
