---
title: "gRPC in Python"
aliases:
  - "gRPC Index"
  - "gRPC Study Guide"
tags:
  - grpc
  - python
  - protobuf
---

# gRPC in Python

Start with a working `Greeter` client and server. Then follow a remote procedure call (RPC) through the network and see how four call patterns share one `UserService`.

## Build your first service

- [[01_gRPC_Overview|01. gRPC overview]] — Define `SayHello`, run both processes, and trace the reply.
- [[02_gRPC_Protobuf_And_Python_Code_Generation|02. Protocol Buffers and Python code generation]] — Follow a `.proto` definition into `*_pb2.py` and `*_pb2_grpc.py` and see how messages become bytes.
- [[03_gRPC_Python_Server|03. The Python server]] — Implement a servicer, register handlers, and start the server.
- [[04_gRPC_Python_Client|04. The Python client]] — Create a channel and a stub. Compare calling a method with awaiting its result.

## Follow concurrent calls

- [[05_gRPC_Streaming_Patterns|05. Four RPC patterns]] — Compare unary, client-streaming, server-streaming, and bidirectional calls.
- [[06_gRPC_AsyncIO_And_Concurrency|06. AsyncIO and concurrency]] — See how the event loop schedules tasks and how `asyncio.gather()` coordinates them.
- [[07_gRPC_HTTP2_And_TCP|07. HTTP/2 and TCP]] — Trace `GetUser` through message framing, HTTP/2 streams, and a shared connection.
- [[08_gRPC_Stream_And_Connection_Shutdown|08. Stream and connection shutdown]] — Distinguish HTTP/2 `END_STREAM` from TCP `FIN` and `RST`.

## Handle failures and shared state

- [[09_gRPC_Context_And_Errors|09. Context, errors, deadlines, and cancellation]] — Choose a status, abort a call, and interpret the result on the client.
- [[10_gRPC_Queues_And_Shared_State|10. Queues, subscribers, and locks]] — Broadcast events, handle slow consumers, and protect shared state.

## Review and apply

- [[11_gRPC_Interview_Questions|11. Interview questions]] — Try answering each question before checking the explanation.
- [[12_gRPC_Advanced_UserService|12. Inside the advanced UserService]] — Follow an upload from the client to every active watcher in the [[Code_examples/grpc_advanced/README|example project]].
