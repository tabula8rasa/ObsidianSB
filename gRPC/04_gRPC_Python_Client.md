---
title: "04. A gRPC Client in Python"
aliases:
  - "Python gRPC Client"
  - "gRPC Channels and Stubs"
tags:
  - grpc
  - python
  - asyncio
---

# 04. A gRPC Client in Python

Use a **channel** to manage connectivity and a generated **stub** to call the service. In `grpc.aio`, calling the unary method `stub.GetUser(request)` initiates the remote procedure call (RPC). Awaiting the result can happen later.

## Call GetUser

Inside an async function, request user `1` from the [[03_gRPC_Python_Server|Python server]]. The [[12_gRPC_Advanced_UserService|example service]] starts with a user named Alice, so `response.user.name` should be `"Alice"`.

```python
async with grpc.aio.insecure_channel(
    "localhost:50051"
) as channel:
    stub = users_pb2_grpc.UserServiceStub(channel)

    response = await stub.GetUser(
        users_pb2.GetUserRequest(user_id=1)
    )
```

| Expression | What it does |
| --- | --- |
| `grpc.aio.insecure_channel("localhost:50051")` | Sets the target and creates a channel without Transport Layer Security (TLS). |
| `async with ... as channel` | Keeps the channel available inside the block and closes it on exit. |
| `users_pb2_grpc.UserServiceStub(channel)` | Builds client callables with the method path, RPC type, request serializer, and response deserializer for each method. |

**Connection establishment can be lazy.** Creating a channel or entering the block gives no guarantee that a TCP handshake has completed. The first RPC typically needs the connection. Stub construction happens locally, so an unreachable server may only become apparent during a call or a connectivity check.

## Separate initiation from waiting

Split the last statement into two steps inside the channel block.

```python
request = users_pb2.GetUserRequest(user_id=1)
call = stub.GetUser(request)
response = await call
```

The returned `Call` is an awaitable representing an RPC already in progress. By comparison, calling an ordinary `async def foo()` creates a coroutine object.

```python
coro = foo()
```

To run that coroutine, use `await coro` or schedule it with `asyncio.create_task(coro)`.

## Share a channel across calls

The channel manages transport connections, reconnection, HTTP/2 multiplexing, and connection lifetimes. A channel can use different numbers of TCP connections over its lifetime. A single ready HTTP/2 connection can carry many RPCs.

```python
call1 = stub.GetUser(req1)
call2 = stub.GetUser(req2)
call3 = stub.GetUser(req3)

r1 = await call1
r2 = await call2
r3 = await call3
```

All three calls can overlap because the client initiates them before the first `await`. Here is one possible mapping on a shared connection.

```text
one HTTP/2 connection

stream 1 → RPC 1
stream 3 → RPC 2
stream 5 → RPC 3
```

[[07_gRPC_HTTP2_And_TCP|HTTP/2]] distinguishes streams by `stream_id`. TCP sees a single byte stream.

## Handle failures

Set a three-second timeout and inspect the [[09_gRPC_Context_And_Errors|gRPC status and details]] if the call fails.

```python
try:
    response = await stub.GetUser(
        request,
        timeout=3,
    )
except grpc.aio.AioRpcError as error:
    print(error.code())
    print(error.details())
```

## Practice

With the channel open and `request` defined, run this experiment in place of the immediate `await`. Log the time on the server when `GetUser` runs.

```python
call = stub.GetUser(request)

print("RPC initiated")

await asyncio.sleep(10)

print("Now await")

response = await call
```

Compare the server log with the two client messages. The server can receive the request, run the handler, and send its response during the ten-second sleep, before the client prints `Now await`.

---

[[03_gRPC_Python_Server|← Previous (03)]] · [[00_gRPC_Index|Course index]] · [[05_gRPC_Streaming_Patterns|Next (05) →]]
