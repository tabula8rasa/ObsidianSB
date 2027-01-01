---
title: "08. gRPC Stream and Connection Shutdown"
aliases:
  - "HTTP/2 END_STREAM and TCP FIN"
  - "Half-Closing a gRPC Stream"
tags:
  - grpc
  - http2
  - tcp
  - streaming
---

# 08. gRPC Stream and Connection Shutdown

Follow a three-user upload to see how a client can finish sending requests, receive a reply, and keep the connection open for other remote procedure calls (RPCs).

```text
End of one Protobuf message
    ≠ end of a gRPC request or response stream
    ≠ end of the TCP connection
```

## Send a finite batch

The client-streaming method `UploadUsers` accepts a sequence of users and returns one summary.

```proto
rpc UploadUsers(stream User)
    returns (UploadUsersResponse);
```

Pass an asynchronous generator to the stub as the request iterator.

```python
async def one_batch():
    yield User(id=1)
    yield User(id=2)
    yield User(id=3)
```

Each `yield` supplies one message. When the generator finishes after the third user, the gRPC runtime signals that the client has finished sending on this HTTP/2 stream. The diagram shows the logical sequence. The `END_STREAM` flag can travel on the final data frame.

```text
CLIENT                        SERVER
User 1 ─────────────────────►
User 2 ─────────────────────►
User 3 ─────────────────────►
END_STREAM ─────────────────►
```

The server sees end-of-file (EOF) for this request stream. Once the handler has consumed all three messages, its loop ends.

```python
async for user in request_iterator:
    ...
```

## Receive the reply after a half-close

The client's `END_STREAM` **half-closes the HTTP/2 stream**. The server can still send its `UploadUsersResponse`.

```text
CLIENT → SERVER    closed
CLIENT ← SERVER    still open
```

Once the server sends the reply and final status and ends its side of the stream, the RPC is complete.

```text
CLIENT → SERVER    closed
CLIENT ← SERVER    closed
```

Other calls on the same connection can continue.

```text
TCP connection
├── UploadUsers stream   DONE
├── WatchUsers stream    OPEN
├── SyncUsers stream     OPEN
└── New RPCs can still start
```

## Recognize connection shutdown

| Signal | Scope | Meaning |
| --- | --- | --- |
| HTTP/2 `END_STREAM` | One direction of one stream | The sender has finished its side of the stream. |
| HTTP/2 `GOAWAY` | HTTP/2 connection | The recipient must stop opening new streams on this connection. Existing calls may still finish. |
| TCP `FIN` | One direction of the entire connection | The sender has finished sending bytes in that direction. |
| TCP `RST` | Entire TCP connection | The connection resets abruptly. |

A graceful TCP shutdown can look like this. Each side sends its own `FIN`. Like `SYN`, each `FIN` consumes one TCP sequence number.

```text
CLIENT                  SERVER
FIN ──────────────────►
    ◄──────────────── ACK
    ◄──────────────── FIN
ACK ──────────────────►
```

## Practice

Keep `WatchUsers` running while you finish an `UploadUsers` batch on the same connection. On Linux, inspect the socket before and after closing the channel.

```bash
ss -tan | grep 50051
```

**Check your result.** The upload can return a summary while the socket stays `ESTABLISHED` and the watcher keeps receiving events. A TCP `FIN` may appear when the underlying transport closes. After a graceful shutdown, one endpoint may remain in `TIME_WAIT` as part of normal TCP operation.

---

[[07_gRPC_HTTP2_And_TCP|← Previous (07)]] · [[00_gRPC_Index|Course index]] · [[09_gRPC_Context_And_Errors|Next (09) →]]
