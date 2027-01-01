---
title: "05 HTTP Message Framing"
aliases:
  - "HTTP Message Boundaries"
  - "How HTTP Determines Message Length"
tags:
  - http
  - tcp
  - quic
---

# 05 HTTP Message Framing

**Framing** is the set of rules a parser uses to find message boundaries. Follow a request through HTTP/1.1, HTTP/2 and HTTP/3 to see how the receiver knows when it has the complete body.

## Why a socket read cannot identify a message

Suppose an HTTP request takes 5,000 bytes. One possible division into TCP segments is shown below.

```text
Segment          1       2       3       4
Payload bytes    1400    1400    1400    800
```

The same request could arrive with different segmentation. TCP presents an ordered sequence of bytes. Three requests in a row look like one continuous sequence to TCP.

A single `recv()` can return part of a message or the end of one message and the start of the next. A parser must keep any bytes beyond the current message for the next one. See [[01_HTTP_TCP_Byte_Streams_And_Sockets|TCP byte streams and sockets]].

## HTTP/1.1 from headers to body

### 1. Find the empty line

Each line of the request head ends with a carriage return and line feed (`\r\n`). An empty line ends the headers. In this example, the escape sequences show the actual line endings. The body ends at the closing brace.

```text
POST /users HTTP/1.1\r\n
Host: example.com\r\n
Content-Length: 15\r\n
\r\n
{"name":"Ilya"}
```

The parser looks for `\r\n\r\n`, even when that sequence spans two reads. This delimiter tells it where the headers end. The message framing rules determine whether a body follows.

### 2. Count the body bytes

For this request, `Content-Length: 15` tells the parser to consume exactly 15 bytes after the empty line. A possible sequence of reads looks like this.

```text
Body bytes buffered     Parser decision
 5 of 15                Wait for 10 more bytes
12 of 15                Wait for 3 more bytes
15 of 15                Body complete
```

The JSON `{"name":"Ilya"}` occupies 15 bytes in UTF-8. Appending one line feed (`\n`) makes it 16 bytes. Count the encoded bytes, since a single character can occupy multiple bytes.

### 3. Recognize other ways a message can end

If the sender does not know the total size in advance, HTTP/1.1 allows **chunked transfer coding**. The sender includes this header.

```http
Transfer-Encoding: chunked
```

Each chunk starts with its size in hexadecimal. The size counts only the chunk data. Here the second chunk begins with a space.

```text
5\r\n
HELLO\r\n
6\r\n
 WORLD\r\n
0\r\n
\r\n
```

The decoded body is `HELLO WORLD` (11 bytes). The zero-sized chunk ends the data. Optional trailer fields can follow, then an empty line ends the message.

Some HTTP/1.x responses instead use **connection close** to delimit the body. That connection cannot carry another exchange. An interrupted transfer may also be indistinguishable from a complete response.

### Which rule applies?

For common valid HTTP/1.1 messages, apply the first matching row. [RFC 9112, section 6.3](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3) covers the full precedence and error rules.

| Message or condition | Where the message ends |
| --- | --- |
| Response to `HEAD`, or a `1xx`, `204` or `304` response | At the empty line after the headers, even if a length is present. |
| Successful `CONNECT` response | At the empty line. Subsequent bytes belong to the tunnel. |
| Final transfer coding is `chunked` | After the zero-sized chunk, optional trailers and final empty line. |
| Response with a transfer coding other than `chunked` as its final coding | When the connection closes. |
| Valid `Content-Length` without `Transfer-Encoding` | After the specified byte count. |
| Remaining request with neither field | At the empty line. The body length is zero. |
| Remaining response with neither field | When the connection closes. |

A sender must never combine `Transfer-Encoding` and `Content-Length` in one message. A request with a transfer coding that does not end in `chunked` has no reliable boundary. The server must return `400 Bad Request` and close the connection.

## HTTP/2 separates frames from messages

An HTTP/2 parser reads a fixed-size frame header containing the payload length, type, flags and stream ID. The length locates the next **frame**. The stream ID tells the parser which exchange the frame belongs to. The `END_STREAM` flag marks the end of one direction of the **stream**.

Here are the response frames on one connection. Each line shows the next frame in wire order after TLS decryption.

```text
Stream 1    HEADERS
Stream 3    HEADERS
Stream 1    DATA
Stream 5    HEADERS
Stream 3    DATA + END_STREAM
Stream 1    DATA
Stream 5    DATA + END_STREAM
Stream 1    DATA + END_STREAM
```

Stream 3 finishes first, followed by 5 and then 1. For stream 1 alone, the sequence is `HEADERS → DATA → DATA → DATA + END_STREAM`. HTTP/1.1 cannot interleave those responses on a single connection.

A bodyless message can end on its first `HEADERS` frame. When there are trailers, a final `HEADERS` frame carries the flag. See [HTTP/2 message framing](https://www.rfc-editor.org/rfc/rfc9113.html#section-8.1).

## HTTP/3 uses the end of a QUIC stream direction

HTTP/3 sends frames inside a QUIC stream. Each HTTP/3 frame carries its type and length. QUIC already identifies the stream, so the HTTP/3 frame needs no stream ID.

The sender finishes its direction of the request stream using QUIC's `FIN` signal. The receiver needs all bytes through the final offset to see a clean end. A UDP datagram boundary says nothing about message completion. The connection stays available for other streams. See [HTTP/3 request and response exchanges](https://www.rfc-editor.org/rfc/rfc9114.html#section-4.1).

In both HTTP/2 and HTTP/3, a `content-length` field on a message carrying content lets the receiver check the byte count. The stream still supplies the end signal. Neither version uses HTTP/1.1 chunked transfer coding.

## Practice

A protocol can delimit messages with a fixed size, a length prefix, a separator, chunks, connection closure or a sequence of frames. Identify which rules apply when a single HTTP/1.1 socket read contains these bytes.

```text
POST /users HTTP/1.1\r\nHost: example.com\r\nContent-Length: 15\r\n\r\n{"name":"Ilya"}GET /users HTTP/1.1\r\n
```

Where does the first request end? What should the parser keep, and can it process the second request yet?

> [!success]- Check your answer
> The empty line ends the first header section. Counting 15 body bytes ends the request at `}`. Keep `GET /users HTTP/1.1\r\n` as the next request line. The parser still needs the rest of the second request's headers and the terminating empty line.

---

[[04_HTTP_3_And_QUIC|← Lesson 04]] · [[00_HTTP_Index|Course index]] · [[06_HTTP_In_Production_With_FastAPI|Lesson 06 →]]
