---
title: "01. gRPC Overview"
aliases:
  - "Getting Started with gRPC in Python"
tags:
  - grpc
  - python
  - protobuf
---

# 01. gRPC Overview

**gRPC** lets one application call a method in another process. In this lesson, run a Python client and server, then trace a remote procedure call (RPC) from the client to the server and back.

With an HTTP API, you might describe an operation as `POST /users/123`. With gRPC, you call a service method such as `UserService.GetUser(...)`. The syntax looks local, but the request still crosses a network.

```text
Python method call → gRPC → HTTP/2 → TCP → another process
```

Serialization and network latency cost time. A disconnect or an expired deadline can leave the client unsure whether the server completed the operation. Account for partial failure before retrying.

## 1. Define the service

Save the Protocol Buffers (Protobuf) contract in `service.proto`. The `Greeter` service has one **unary** method. It takes one request and returns one reply on success.

```proto
syntax = "proto3";

message HelloRequest {
  string name = 1;
}

message HelloReply {
  string message = 1;
}

service Greeter {
  rpc SayHello(HelloRequest) returns (HelloReply);
}
```

Install the Python runtime and compiler tools in a virtual environment.

```bash
python -m pip install grpcio grpcio-tools
```

Run the compiler from the directory containing the contract.

```bash
python -m grpc_tools.protoc \
  -I. \
  --python_out=. \
  --pyi_out=. \
  --grpc_python_out=. \
  service.proto
```

Check for three generated files alongside the original.

```text
service.proto
service_pb2.py
service_pb2.pyi
service_pb2_grpc.py
```

## 2. Implement the server

Save this as `server.py` and run `python server.py`. The **servicer** implements the generated server interface. Its `context` holds the server-side state of one RPC.

```python
import asyncio
import grpc

import service_pb2
import service_pb2_grpc


class Greeter(service_pb2_grpc.GreeterServicer):
    async def SayHello(self, request, context):
        return service_pb2.HelloReply(
            message=f"Hello, {request.name}!"
        )


async def serve():
    server = grpc.aio.server()

    service_pb2_grpc.add_GreeterServicer_to_server(
        Greeter(),
        server,
    )

    server.add_insecure_port("[::]:50051")

    await server.start()
    await server.wait_for_termination()


asyncio.run(serve())
```

The wildcard address can expose this unencrypted server beyond your machine. For local testing, you can use `127.0.0.1:50051` on both sides.

## 3. Call the server

In the same directory, save this as `client.py`. The **channel** manages client connections and reconnection across calls. The **stub** exposes the generated client methods for one service.

```python
import asyncio
import grpc

import service_pb2
import service_pb2_grpc


async def run():
    async with grpc.aio.insecure_channel(
        "localhost:50051"
    ) as channel:
        stub = service_pb2_grpc.GreeterStub(channel)

        response = await stub.SayHello(
            service_pb2.HelloRequest(name="Ilya")
        )

        print(response.message)


asyncio.run(run())
```

Leave the server running and execute `python client.py` in a second terminal. Expect one line of output.

```text
Hello, Ilya!
```

## Trace the call

In `grpc.aio`, you can split the expression `response = await stub.SayHello(request)` into two steps.

```python
call = stub.SayHello(request)
response = await call
```

Calling the stub initiates the RPC. The `await` waits for the result. A single RPC attempt typically uses one HTTP/2 stream. A single Transmission Control Protocol (TCP) connection can carry many such streams concurrently.

1. The client calls `HelloRequest.SerializeToString()` on the request. gRPC frames the bytes and sends them over an HTTP/2 stream running over TCP.
2. The server routes the request by RPC method, decodes the bytes with `HelloRequest.FromString()`, and calls `Greeter.SayHello(request, context)`.
3. The handler returns a `HelloReply`. gRPC calls its `SerializeToString()` method and sends the bytes back over the same stream.
4. The client decodes the reply with `HelloReply.FromString()`. The waiting coroutine receives the resulting object as `response`.

## Choose an RPC type

| RPC type | Requests | Responses on success |
| --- | --- | --- |
| Unary | One | One |
| Client streaming | Stream | One |
| Server streaming | One | Stream |
| Bidirectional streaming | Stream | Stream |

See [[05_gRPC_Streaming_Patterns|The four RPC types and streaming]] for examples of each pattern.

gRPC works well for frequent calls between services, streaming, and internal platform APIs where clients in several languages share a strict contract. For public browser APIs, REST with JSON is often easier to call and debug.

## Practice

Change the client name to `"Alice"` and rerun only the client. Check that it prints `Hello, Alice!`. The handler reads a new request on every call, so the server can keep running unchanged.

---

[[00_gRPC_Index|Course index]] · [[02_gRPC_Protobuf_And_Python_Code_Generation|Next (02) →]]
