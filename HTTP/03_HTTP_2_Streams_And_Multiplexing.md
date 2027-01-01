---
title: "03 HTTP/2 Streams and Multiplexing"
aliases:
  - "HTTP/2 Multiplexing"
  - "HTTP/2 Frames and Head-of-Line Blocking"
tags:
  - http
  - http2
  - tcp
---

# 03 HTTP/2 Streams and Multiplexing

**Multiplexing** lets a server send parts of several responses over one TCP connection. Follow three downloads to see why a small stylesheet can finish before a large image and why a lost TCP segment can still delay both.

## Three requests on one connection

An **HTTP/2 stream** is a logical, bidirectional channel within a connection. The client opens a stream for each request, and the server sends the corresponding response on that same stream. Client-initiated streams use odd identifiers.

| Resource | Request | Stream ID | Response size |
| --- | --- | --- | --- |
| A | `GET /large.jpg` | 1 | 10 MB |
| B | `GET /style.css` | 3 | 30 KB |
| C | `GET /app.js` | 5 | 50 KB |

With [[02_HTTP_Versions_1_0_And_1_1|HTTP/1.1]], the browser can reuse a connection. Even if it sends all three requests in advance (pipelining), the server must send the responses in request order. A slow A delays B and C. This is **HTTP head-of-line (HOL) blocking**. Browsers historically opened several TCP connections to fetch resources in parallel.

HTTP/2 lets the server switch between streams. Both timelines show a possible response order on a single connection. Widths are illustrative.

```text
Time →
HTTP/1.1   [AAAAAAAAAAAAAAAAAAAAAAAAAAAA][BB][CCC]
HTTP/2     [AAAA][B][AAAA][CC][B][AAAA][C][AAAAAAAAAAAAAAAA]
                              ↑
                              stylesheet complete
```

The browser can start using the stylesheet while the image is still downloading. The actual timing depends on how the server schedules the streams and how much data it can send.

## How the receiver separates responses

HTTP/2 encodes messages as binary **frames**. Each frame has a nine-byte header followed by a payload. Here is one possible frame carrying part of the stylesheet.

```text
Length     16384   (payload bytes)
Type       DATA
Flags      0
Stream ID  3
Payload    <16384 bytes of CSS>
```

The receiver reads the length to locate the next frame and the stream ID to route the current payload. For example, after the response headers, the server could interleave these data frames.

```text
On the connection    [A1][B1][A2][C1][B2][A3][C2] ...

Stream 1 (image)     A1 + A2 + A3 + ...
Stream 3 (CSS)       B1 + B2
Stream 5 (script)    C1 + C2
```

Each stream keeps its own order. The receiver can pass B1 to the stylesheet parser as soon as it is available.

### When one direction ends

The `END_STREAM` flag marks the end of the sender's side of a stream. A client can finish a bodyless request in its first `HEADERS` frame. The server can still send the response on that stream.

```text
Stream 5
Client → server    HEADERS + END_STREAM
Server → client    HEADERS → DATA → DATA → DATA + END_STREAM
```

If the response includes trailing fields, the final `HEADERS` carries `END_STREAM`. See [[05_HTTP_Message_Framing|HTTP message framing]] for how a parser recognizes the end of each message.

### Why repeated headers cost less

Requests to the same site often repeat the authority (usually `:authority` in place of `Host`), `user-agent`, `accept`, cookies and authorization credentials. HTTP/2 uses **HPACK** to compress header fields. For instance, a later request can refer to an indexed field by number. Encoders can mark sensitive fields such as `authorization` as never indexed.

## What TCP sees

The [[01_HTTP_TCP_Byte_Streams_And_Sockets|TCP byte stream]] carries the serialized frames. For HTTPS, Transport Layer Security (TLS) encrypts them first.

```text
HTTP/2 streams → HTTP/2 frames → TLS records (for HTTPS)
    → TCP byte stream → TCP segments → IP packets
```

A frame can span several TCP segments, and one segment can carry bytes from several small frames. TCP has no knowledge of stream IDs. Its acknowledgments cover byte positions. Its sliding window allows many bytes to be in flight, so sending B1 need not wait for an acknowledgment of A1.

## How a lost segment delays other streams

Suppose a segment carrying part of the image is lost. Later bytes carrying script and stylesheet data reach the receiving machine.

```text
TCP receive buffer
[A data][B data][gap in A][C data][B data]
                 ↑         └── buffered until the gap is filled
                 next byte TCP needs
```

TCP delivers bytes in order. Until it recovers the missing range, the HTTP/2 parser cannot see the later frames, even if all the remaining stylesheet bytes are already in memory. This is **TCP head-of-line blocking**.

HTTP/2 removes the requirement to finish response A before sending response B. [[04_HTTP_3_And_QUIC|HTTP/3 and QUIC]] take the next step by giving the transport separate ordered streams.

For the wire format and stream rules, see [RFC 9113, sections 4 and 5](https://www.rfc-editor.org/rfc/rfc9113.html#section-4).

## Practice

The server sends `A1 B1 A2 C1 B2`, and B2 carries `END_STREAM`. Can the browser finish B before A? What changes if TCP loses the bytes carrying A2 and receives everything else?

> [!success]- Check your answer
> With no loss, B finishes at B2 even though A is still open. With A2 missing, TCP holds back C1 and B2. Once the gap is filled, the browser can finish B without waiting for the rest of the image.

---

[[02_HTTP_Versions_1_0_And_1_1|← Lesson 02]] · [[00_HTTP_Index|Course index]] · [[04_HTTP_3_And_QUIC|Lesson 04 →]]
