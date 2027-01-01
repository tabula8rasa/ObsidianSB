---
title: "01 TCP Byte Streams and Sockets"
aliases:
  - "TCP Sequence Numbers and Reliability"
  - "TCP Streams and Sockets"
tags:
  - http
  - tcp
  - networks
  - transport-layer
---

# 01 TCP Byte Streams and Sockets

**Transmission Control Protocol (TCP)** gives applications a reliable, ordered stream of bytes in each direction. Follow two writes through a connection to see why HTTP has to define its own message boundaries and why a single missing byte can delay several responses.

## Why two writes can arrive in one read

Suppose both calls to `send()` accept all five bytes.

```python
sock.send(b"HELLO")
sock.send(b"WORLD")
```

The receiving application calls `recv()` with room for at least ten bytes each time. Any of these results is possible.

| First read | Second read |
| --- | --- |
| `b"HELLO"` | `b"WORLD"` |
| `b"HEL"` | `b"LOWORLD"` |
| `b"HELLOWORLD"` | All ten bytes have already arrived |

The bytes stay in order across reads. The receiver cannot infer the boundaries of the original writes. An application protocol needs a rule for finding the end of each message. This is called **[[05_HTTP_Message_Framing|framing]]**.

## Where TCP fits

The application serializes an HTTP request, a JSON document, an image, a file, a string, or a Protocol Buffers message into bytes. TCP carries those bytes in segments. The Internet Protocol (IP) carries the segments in packets.

The Open Systems Interconnection (OSI) model divides this work into seven layers. The four-layer TCP/IP model groups several of them together.

| OSI layer | TCP/IP layer | Unit | Responsibility |
| --- | --- | --- | --- |
| 7 Application | Application | Message | Network services such as HTTP |
| 6 Presentation | Application | Data | Encoding and encryption |
| 5 Session | Application | Data | Managing sessions |
| 4 Transport | Transport | Segment or datagram | End-to-end communication and, for TCP, reliability |
| 3 Network | Internet | Packet | Logical addressing and routing |
| 2 Data link | Link | Frame | Local delivery and link-layer addressing |
| 1 Physical | Link | Bit | Signals and transmission media |

> [!example]- Original diagram of the two models (Russian)
> ![[Pasted image 20260917123427.png|1100]]

## How TCP numbers the stream

A **sequence number** identifies a position in the byte stream. Suppose two HTTP requests occupy 3,000 and 2,000 bytes. Count from zero for this example.

```text
Byte offsets   0–999    1000–1999    2000–2999    3000–3999    4000–4999
HTTP           [          request 1          ]    [     request 2      ]
TCP            [                    one byte stream                    ]
```

A new request never resets the count. On another connection, three requests could occupy consecutive ranges `1000–2499`, `2500–3999`, and `4000–6199`. TCP sees bytes `1000` through `6199` without knowing which belong to each request.

### Each direction has its own sequence numbers

TCP is **full duplex**. Both endpoints can send at the same time. Each chooses its own initial sequence number (ISN) during connection setup. The synchronization flag (`SYN`) consumes one position in that direction.

| Direction | Example ISN | First data byte |
| --- | ---: | ---: |
| Client → server | 1,923,000,000 | 1,923,000,001 |
| Server → client | 817,000,000 | 817,000,001 |

The sequence number field is 32 bits wide. Arithmetic wraps modulo $2^{32}$, so the position after `4294967295` is `0`.

## How TCP keeps data in flight

An **acknowledgment (ACK)** tells the sender which byte the receiver expects next. In the zero-based example, `ACK = 3000` means the receiver has a continuous sequence through byte `2999`. This is a *cumulative* acknowledgment. The receiving application might still be waiting to read those bytes.

TCP uses a **sliding window**. The sender can transmit several segments before an acknowledgment arrives, then send more as acknowledgments advance the window.

```text
Sender                         Receiver
segment 1  ------------------------>
segment 2  ------------------------>
segment 3  ------------------------>
segment 4  ------------------------>
segment 5  ------------------------>
           <-------------------- ACK
```

Two limits govern how many unacknowledged bytes can be in flight.

- The **receive window** (`rwnd`) advertises how much data the receiver can accept.
- The **congestion window** (`cwnd`) reflects how much data the sender estimates the network can handle.

A useful approximation is `send window ≈ min(rwnd, cwnd)`. With a 10,000-byte limit and 6,000 bytes already in flight, the sender has room for roughly 4,000 more.

## What happens when bytes go missing

Return to the two requests. The last 1,000 bytes of the first request are missing, but the entire second request has arrived.

```text
0–999       received
1000–1999   received
2000–2999   missing
3000–3999   received
4000–4999   received
```

1. The receiver keeps reporting `ACK = 2000`. Byte `2000` is still the first gap.
2. If the endpoints negotiated **selective acknowledgment (SACK)**, the receiver can also report that it has bytes `3000–4999`. This helps the sender identify the missing range.
3. The sender can infer loss from acknowledgment patterns and retransmit the missing data. A retransmission timer also allows recovery if acknowledgments fail to arrive.
4. Once bytes `2000–2999` arrive, the receiver can acknowledge the entire range with `ACK = 5000` and make the remaining bytes available in order.

### Why the second request has to wait

The operating system can buffer later bytes while the application waits for the gap to close. Imagine six consecutive blocks in the receive buffer.

```text
Before retransmission    [1][2][?][4][5][6]    readable through 2
After retransmission     [1][2][3][4][5][6]    readable through 6
```

This delay is **TCP head-of-line blocking**. It affects later bytes in the same direction on the same connection. Several independent [[03_HTTP_2_Streams_And_Multiplexing|HTTP/2 streams]] can share that direction, so loss affecting one stream can delay data for others.

## How one server port handles many clients

A server creates a **listening socket** with `socket()`, binds it to a local address and port with `bind()`, and calls `listen()`. The listener might accept connections on port `443` across all local interfaces (`*:443`). Each successful `accept()` returns a separate **connected socket** for exchanging data with one client.

```text
Listening socket  *:443
├── Connection A     send buffer A     receive buffer A
├── Connection B     send buffer B     receive buffer B
└── Connection C     send buffer C     receive buffer C
```

For an established TCP connection, the kernel matches four values, called the **four-tuple**. The IP header supplies the source and destination IP addresses. The TCP header supplies the source and destination ports.

```text
A    192.168.1.20:51000 → 203.0.113.10:443
B    192.168.1.21:53000 → 203.0.113.10:443
```

Both packets reach port `443`. Their source addresses and ports distinguish the connections, so the kernel can place each payload in the correct receive buffer. Thousands of connections can share a listening port while keeping their own sequence numbers, acknowledgments, and buffers.

## Practice

Connection A has received bytes `0–1999` and `3000–4999`. Connection B has received all ten bytes of `HELLOWORLD`. What cumulative ACK should A send? Can B read its data? Can B tell how many times the sender called `send()`?

> [!success]- Check your answer
> A sends `ACK = 2000` and waits for the missing range. B can read all ten bytes, possibly across several calls, because its receive buffer is independent. The bytes alone reveal nothing about the number of writes.

---

[[00_HTTP_Index|Course index]] · [[02_HTTP_Versions_1_0_And_1_1|Lesson 02 →]]
