---
title: "11. gRPC Interview Questions"
aliases:
  - "gRPC Interview Prep"
tags:
  - grpc
  - python
  - asyncio
  - protobuf
---

# 11. gRPC Interview Questions

Practice explaining a remote procedure call (RPC) from the generated Python method to the network and back. Try answering each question aloud before reading the answer.

## Contracts and generated code

**What is gRPC?** It is a framework for calling methods across applications. It supports unary and streaming calls over HTTP/2. Services typically define their contracts with Protocol Buffers (Protobuf).

**How does gRPC differ from Protobuf?** Protobuf defines message schemas and serializes data. gRPC handles remote calls, streaming, status codes, and transport behavior. You can use Protobuf independently.

**What does `protoc` generate?** With the Python generator and the gRPC Python plugin, the [[02_gRPC_Protobuf_And_Python_Code_Generation|generated modules]] divide the work as follows.

```text
*_pb2.py       → Protobuf messages and descriptors
*_pb2_grpc.py  → stub, servicer, and registration helpers
```

**What is a stub?** A generated client proxy. Each method knows the RPC path, the request serializer, the response deserializer, and which directions use streams.

**What is a servicer?** The generated base class defines the server interface. You supply the method implementations in a subclass.

**What does the registration function do?** It maps RPC paths to Python handlers and specifies the deserializers, serializers, and cardinality (one message or a stream in each direction).

## Channels and calls

**What is a channel?** It manages client connectivity, HTTP/2 transport, reconnection, and multiplexing of concurrent calls.

**When does the TCP connection open?** Connection setup can be lazy. Creating an `insecure_channel()` may return before a connection exists. The first RPC usually needs one.

**What happens when you call `stub.Method(request)` in `grpc.aio`?** The stub initiates the RPC and returns a call object. For a unary method, you can wait for the reply later.

```python
call = stub.Method(request)
response = await call
```

**What are the four RPC patterns?** The first term describes requests and the second describes responses.

```text
unary-unary    → one request, one response
stream-unary   → client streaming
unary-stream   → server streaming
stream-stream  → bidirectional streaming
```

**Why does an infinite client stream prevent a final batch summary?** A handler that summarizes the entire batch must finish reading the requests first. An infinite iterator keeps that loop open. Send finite batches or use bidirectional streaming for ongoing replies.

**How does the server detect the end of the request stream?** When the client iterator finishes normally, gRPC signals `END_STREAM` on the HTTP/2 request side. The server sees end-of-stream, and `async for request in request_iterator` ends.

## Transport and message boundaries

**Is that a TCP `FIN`?** No. HTTP/2 `END_STREAM` closes one direction of one stream. TCP `FIN` closes one direction of the whole connection.

**What is HTTP/2 multiplexing?** Frames from several streams share one TCP connection. Stream IDs let the receiver separate the calls.

```text
stream 1 → RPC A
stream 3 → RPC B
stream 5 → RPC C
```

**Does one gRPC message equal one TCP packet?** No. TCP delivers an ordered byte stream. A message can span segments, and a segment can carry bytes from several messages.

**How does gRPC find message boundaries?** A five-byte prefix precedes each serialized payload.

```text
1 byte   → compression flag
4 bytes  → payload length in bytes, big-endian
N bytes  → payload
```

**What happens when the channel closes?** gRPC shuts down the channel's transport resources. When the underlying TCP connection closes gracefully, you may see a `FIN`. An individual RPC can finish while the connection stays open.

## Errors and deadlines

**What does `context.abort()` do?** On an asynchronous server, `await context.abort(...)` ends the current RPC with the specified status and details. The client typically receives a `grpc.aio.AioRpcError`.

**What is a deadline?** The point in time when the caller stops waiting for the RPC. This call sets a timeout of three seconds.

```python
await stub.GetUser(req, timeout=3)
```

**Why can retries be dangerous?** The server may have committed a change before the reply was lost. Retrying can apply the change twice. Make the operation idempotent or deduplicate requests.

## Concurrency and shared state

**How does `grpc.aio` handle multiple calls?** When a handler suspends at an `await`, the `asyncio` event loop can run other ready tasks.

**How does concurrency differ from parallelism?** Concurrent tasks can take turns while waiting for input or output. Parallel tasks run simultaneously. Declaring a function with `async def` alone gives CPU-intensive work no parallelism.

**Why use `asyncio.Queue`?** It lets producers and consumers work independently. A consumer can wait at `await queue.get()` without polling.

**Why give each subscriber its own queue?** Each read removes one item. A shared queue divides work among consumers. Publishing to every subscriber's queue broadcasts the event.

**Why use `asyncio.Lock`?** It protects a critical section when tasks on the same event loop share mutable state and use the same lock.

**Can that lock protect PostgreSQL writes from two replicas?** No. Each process has its own lock. Use database transactions, constraints, or another coordination mechanism shared by the replicas.

**What is backpressure?** A slow consumer limits how fast the producer can proceed. When an `asyncio.Queue(maxsize=100)` fills up, `await queue.put(item)` waits for space.

## Practice

A client finishes uploading three users while another stream watches for changes on the same connection. Which stream ends, and what should the watcher receive?

**Check.** In the [[12_gRPC_Advanced_UserService|UserService example]], the upload receives one summary after the request iterator finishes. The active watcher receives three update events and can keep listening on the same TCP connection.

---

[[10_gRPC_Queues_And_Shared_State|← Previous (10)]] · [[00_gRPC_Index|Course index]] · [[12_gRPC_Advanced_UserService|Next (12) →]]
