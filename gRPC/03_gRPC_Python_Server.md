---
title: "03. A gRPC Server in Python"
aliases:
  - "Python gRPC Server"
  - "grpc.aio.Server"
tags:
  - grpc
  - python
  - asyncio
---

# 03. A gRPC Server in Python

Follow a `GetUser` remote procedure call (RPC) from the listening socket to a Python handler and back. The **servicer** implements the application logic, while the gRPC server manages connections and dispatches calls.

## Set up the server

This skeleton uses the [[02_gRPC_Protobuf_And_Python_Code_Generation|generated Python modules]] and leaves the handler body open for your implementation.

```python
class UserService(
    users_pb2_grpc.UserServiceServicer
):
    async def GetUser(self, request, context):
        ...


async def serve():
    server = grpc.aio.server()

    users_pb2_grpc.add_UserServiceServicer_to_server(
        UserService(),
        server,
    )

    server.add_insecure_port("[::]:50051")

    await server.start()
    await server.wait_for_termination()
```

### 1. Create the server and register a servicer

Immediately after `grpc.aio.server()`, the runtime has an empty server.

```text
server object created
services: none
endpoint: none
started: no
```

To see which instance handles calls, split the registration step in two.

```python
service = UserService()

users_pb2_grpc.add_UserServiceServicer_to_server(
    service,
    server,
)
```

The generated function builds a routing table. Each entry specifies the Python handler, request deserializer, response serializer, and RPC cardinality (one message or a stream in each direction).

```text
/demo.users.v1.UserService/GetUser
       ↓
service.GetUser
```

The servicer is an ordinary Python object. Calls on the same instance can share `self._users`, `self._cache`, `self._subscribers`, and `self._locks`. Each application replica has its own [[10_gRPC_Queues_And_Shared_State|in-memory state]].

### 2. Bind a listening address

```python
address = "[::]:50051"
server.add_insecure_port(address)
```

`[ : : ]` is the IPv6 wildcard address. The server listens on TCP port `50051` without Transport Layer Security (TLS). The runtime handles the system calls. On Linux, you can inspect the listening socket and its owning process with this command.

```bash
ss -ltnp | grep 50051
```

### 3. Start serving and wait for shutdown

After `await server.start()`, the server accepts TCP connections, processes HTTP/2 frames, parses gRPC messages, routes calls, and runs handlers.

`await server.wait_for_termination()` suspends the `serve` task until shutdown. The [[06_gRPC_AsyncIO_And_Concurrency|event loop]] remains free to schedule handlers.

```text
serve Task
    ↓
await wait_for_termination()
    ↓
SUSPENDED

event loop
    ├── GetUser Task
    ├── WatchUsers Task
    ├── UploadUsers Task
    └── SyncUsers Task
```

## Trace a unary call

By the time the handler runs, `request` is already a Protocol Buffers (Protobuf) object.

```text
TCP bytes → HTTP/2 → gRPC framing → Protobuf bytes
          → GetUserRequest.FromString() → request
```

```python
async def GetUser(
    self,
    request: users_pb2.GetUserRequest,
    context: grpc.aio.ServicerContext,
) -> users_pb2.GetUserResponse:
    ...
```

The server creates a [[09_gRPC_Context_And_Errors|context for each RPC]]. It exposes metadata, the deadline, cancellation state, peer information, status, details, and an `abort()` method. The client sends the request message. The context exists on the server.

Once the handler has looked up `user`, it returns a single response.

```python
return users_pb2.GetUserResponse(
    user=user
)
```

The runtime serializes and sends it.

```text
GetUserResponse → SerializeToString() → gRPC framing → HTTP/2 → TCP
```

## Stream multiple responses

A [[05_gRPC_Streaming_Patterns|server-streaming handler]] can use an async generator. In this sketch, `queue` supplies events for the subscriber.

```python
async def WatchUsers(self, request, context):
    while True:
        event = await queue.get()
        yield event
```

Each `yield` supplies one more message and keeps the RPC open. The response stream closes when the generator finishes.

## Which component does what?

| Component | Responsibility |
| --- | --- |
| Servicer | Implements the application logic for each method |
| Generated registration function | Maps method paths to handlers and message conversions |
| `grpc.aio.Server` | Manages the network and server lifecycle |
| Event loop | Schedules asynchronous handlers |

## Practice

Set a breakpoint at the start of the `GetUser` handler in the [[Code_examples/grpc_advanced/README|example project]]. Start the server in a debugger, check port `50051`, and issue a `GetUser` call from the [[04_gRPC_Python_Client|Python client]]. You should see a listening socket and a decoded `GetUserRequest` even while `serve` is waiting for termination.

---

[[02_gRPC_Protobuf_And_Python_Code_Generation|← Previous (02)]] · [[00_gRPC_Index|Course index]] · [[04_gRPC_Python_Client|Next (04) →]]
