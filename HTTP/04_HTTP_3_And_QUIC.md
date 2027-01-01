---
title: "04 HTTP/3 and QUIC"
aliases:
  - "HTTP over QUIC"
  - "QUIC Streams and Connection Migration"
tags:
  - http
  - http3
  - quic
  - udp
---

# 04 HTTP/3 and QUIC

**HTTP/3 runs over QUIC**, a transport that delivers bytes in order separately for each stream. A browser can finish downloading a stylesheet even while QUIC recovers missing bytes from an image on the same connection.

## What happens when part of the image is lost?

Recall the three downloads from [[03_HTTP_2_Streams_And_Multiplexing|HTTP/2 multiplexing]]. With HTTP/2, all three share one ordered TCP byte stream. If some image bytes go missing, TCP buffers everything after the gap, including bytes from other responses.

QUIC tracks a separate sequence of byte offsets for each stream. Suppose a lost packet carried only A2. The labels below represent consecutive ranges of bytes within each stream.

```text
One QUIC connection       Received              Ready to deliver
A  /large.jpg             A1  __  A3            A1
B  /style.css             B1  B2  B3            B1  B2  B3
C  /app.js                C1  C2  C3            C1  C2  C3
```

QUIC holds A3 until it recovers A2. It can deliver all of B and C immediately. This removes **transport head-of-line blocking between independent streams**.

Loss can still affect several downloads. One packet can carry data from multiple streams, and congestion control can reduce the sending rate for all streams sharing the path. The benefit is that a gap in A alone no longer forces B to wait for in-order delivery.

## Why QUIC runs over UDP

Routers, firewalls, network address translation (NAT) devices, load balancers, provider equipment and corporate gateways have long handled TCP and the User Datagram Protocol (UDP). A new transport protocol running directly over IP might fail to cross some of those networks. QUIC uses widely supported UDP datagrams to carry its packets.

```text
HTTP/3 frames → QUIC streams → QUIC packets → UDP datagrams → IP
```

UDP by itself gives no guarantee that a datagram will arrive or that datagrams will arrive in order. QUIC supplies the transport features that HTTP/3 relies on.

| Mechanism | What QUIC does |
| --- | --- |
| Reliable streams | Acknowledges received packets, detects loss and resends missing stream data in new packets. |
| Flow control | Limits how many bytes the sender can send using credits the receiver grants per stream and across the connection. |
| Congestion control | Adjusts how much data can be in flight on the network path. |
| Connection management | Establishes and closes connections, identifies them across path changes and validates new paths. |
| Encryption | Uses the Transport Layer Security (TLS) 1.3 handshake to establish keys for packet protection. |

The [QUIC transport specification](https://www.rfc-editor.org/rfc/rfc9000.html#section-2) describes stream ordering and independent delivery.

## What changes for an HTTPS request?

The application still works with methods such as `GET` and `POST`, header fields, status codes and bodies. The same `GET /users` request can travel through any of these stacks.

| Version | How the request travels |
| --- | --- |
| HTTP/1.1 | Text request line and headers → TLS → TCP → IP |
| HTTP/2 | HTTP/2 frames → TLS → TCP → IP |
| HTTP/3 | HTTP/3 frames → QUIC with integrated TLS 1.3 → UDP → IP |

On a fresh TCP connection, the client usually establishes TCP before beginning the TLS handshake. QUIC negotiates transport parameters and cryptographic keys together. Combining these steps can reduce the number of round trips before the first request.

### Early data on a resumed connection

When reconnecting to a familiar server, a client may be able to send application data in its first flight. This is **zero round-trip time (0-RTT)** early data. The client can send before receiving a handshake response. The server can still reject the early data.

> [!warning] Early data can be replayed
> A replay of a read-only `GET /users` may be acceptable. Replaying `POST /orders` could create a duplicate order. Defer operations with such side effects until the handshake completes. See [RFC 8470 on HTTP early data](https://www.rfc-editor.org/rfc/rfc8470.html#section-3).

## Moving from Wi-Fi to 5G

Ordinary TCP identifies a connection by four values, the source and destination IP addresses and their respective ports. When a phone switches networks, its source address can change. That often forces it to establish a new TCP connection.

QUIC uses **connection IDs** to associate packets with an existing connection even if the network path changes.

```text
Before    Wi-Fi   IP A  ── connection ID X ──┐
                                            ├── same QUIC connection at server
After     5G      IP B  ── connection ID Y ──┘
```

The server can issue several IDs for one connection. The client can switch to a fresh ID on the new path, and the peers can validate that path. Where migration is permitted and the new path works, the downloads can continue without a new connection. See [RFC 9000 on connection migration](https://www.rfc-editor.org/rfc/rfc9000.html#section-9).

## Why a server that supports HTTP/3 may still serve HTTP/2

The client might lack HTTP/3 support, disable it by policy, or fall back after a failed QUIC attempt. A firewall might block UDP, or another network device might disrupt QUIC. Production deployments often offer HTTP/2 and HTTP/1.1 as well.

Check the protocol used for the specific connection in [[06_HTTP_In_Production_With_FastAPI|HTTP in production with FastAPI]].

## Practice

A packet containing A2 and B2 is lost. The browser receives A1, A3, B1, B3 and all of C. Which bytes can it read immediately? Would the answer change if the packet carried only A2 and B2 arrived separately?

> [!success]- Check your answer
> The browser can read A1, B1 and all of C. A3 and B3 each follow a gap in their own stream. If B2 arrives separately, the browser can read all of B while A still waits.

---

[[03_HTTP_2_Streams_And_Multiplexing|← Lesson 03]] · [[00_HTTP_Index|Course index]] · [[05_HTTP_Message_Framing|Lesson 05 →]]
