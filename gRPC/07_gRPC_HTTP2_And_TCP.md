---
title: "07. gRPC over HTTP/2 and TCP"
aliases:
  - "The gRPC Request Path"
  - "gRPC Message Framing and Multiplexing"
tags:
  - grpc
  - http2
  - tcp
---

# 07. gRPC over HTTP/2 and TCP

Trace a `GetUser` remote procedure call (RPC) from a Python stub to the server and back. Each RPC attempt uses an HTTP/2 stream, and many streams can share one TCP connection.

```text
Application code → gRPC → HTTP/2 → TCP → IP → network
```

## 1. Establish a connection

The client initiates the call through the stub.

```python
call = stub.GetUser(request)
```

If the channel has no ready transport, it may need to resolve the target and open a connection.

```text
Resolve target → Initiate connection → TCP handshake

CLIENT                  SERVER
SYN ──────────────────►
    ◄──────────────── SYN+ACK
ACK ──────────────────►
```

After the handshake, TCP enters the `ESTABLISHED` state. The peers initialize HTTP/2 with connection prefaces, including `SETTINGS` frames. The client can then open a stream for `GetUser`.

## 2. Identify the call

HTTP/2 divides traffic into frames. Each client-initiated stream has an odd identifier on its connection.

```text
HTTP/2 connection
├── stream 1
├── stream 3
├── stream 5
└── stream 7
```

**Multiplexing** lets frames from different calls travel over the same TCP connection. The receiver uses the stream ID to route each frame. In this sequence, the first and fourth frames belong to the same call.

```text
[frame stream=1]
[frame stream=5]
[frame stream=3]
[frame stream=1]
[frame stream=7]
```

Within a stream, the request headers identify the method. The server uses `:path` to find the registered handler.

```text
:method = POST
:path = /demo.users.v1.UserService/GetUser
content-type = application/grpc
te = trailers
```

## 3. Find message boundaries

TCP delivers a reliable, ordered byte stream. It has no knowledge of HTTP/2 streams, RPC methods, or Protocol Buffers (Protobuf) messages. A large message can span several TCP segments, and several small writes can share one segment.

```text
1 gRPC message ≠ 1 TCP packet
```

gRPC prefixes each message with five bytes. The receiver reads the length to determine how many payload bytes follow, even when the message spans HTTP/2 `DATA` frames.

```text
[compression][length][protobuf bytes]

1 byte  → compression flag
4 bytes → payload length N, big-endian
N bytes → serialized Protobuf message, compressed if flagged
```

## 4. Dispatch the request and return the reply

For an uncompressed request, the server reads the envelope and deserializes the payload before invoking the Python handler.

```text
HTTP/2 HEADERS (:path = /.../GetUser) → registration lookup
HTTP/2 DATA → gRPC envelope → Protobuf bytes
    ↓
GetUserRequest.FromString() → Python handler
```

The reply travels back on the same HTTP/2 stream.

```text
GetUserResponse object → SerializeToString() → gRPC framing
    ↓
HTTP/2 DATA → TCP → client
    ↓
FromString() → Python GetUserResponse
```

After a successful unary call, the channel can reuse the connection for another call.

```text
RPC 1 completes → TCP connection stays open → RPC 2 starts
```

## Practice

Run a local server on port `50051`. On Linux, check its listening socket with `ss`.

```bash
ss -ltnp | grep 50051
```

Start a capture on the loopback interface before starting the client.

```bash
sudo tcpdump -i lo -nn 'tcp port 50051'
```

Make two consecutive calls through the same channel. While it remains open, check for an established connection in another terminal.

```bash
ss -tnp | grep 50051
```

Stop the capture with `Ctrl+C`. Use these flags to read the trace.

```text
[S]   SYN
[S.]  SYN + ACK
[.]   ACK
[P.]  PSH + ACK
[F.]  FIN + ACK
[R]   RST
```

**Check your result.** If both calls reuse a fresh connection, you should see one handshake for the two calls. A `PSH` flag cannot tell you where a gRPC message ends.

---

[[06_gRPC_AsyncIO_And_Concurrency|← Previous (06)]] · [[00_gRPC_Index|Course index]] · [[08_gRPC_Stream_And_Connection_Shutdown|Next (08) →]]
