---
title: TCP and UDP
aliases:
  - TCP vs UDP
tags:
  - networks
  - tcp
  - udp
  - transport-layer
  - protocols
---

# TCP and UDP

**Transmission Control Protocol (TCP)** delivers an ordered stream of bytes. **User Datagram Protocol (UDP)** delivers individual messages called datagrams, which can be lost, duplicated, or reordered. Both run over the Internet Protocol (IP) and use ports to direct traffic to applications.

## What the receiver sees

Suppose an application sends `HELLO` and then `WORLD` in two separate calls.

```text
TCP   Possible read:    [HELLOWORLD]
      Another split:    [HEL] [LOWOR] [LD]

UDP   Both arrive:      [HELLO] [WORLD]
      First is lost:    [WORLD]
```

TCP preserves byte order. To recover message boundaries, the application needs a framing rule such as a length prefix or a delimiter. UDP preserves each datagram's boundary, so the receiver can process `WORLD` even if `HELLO` never arrives.

| Property | TCP | UDP |
| --- | --- | --- |
| Setup | Connection with a three-way handshake | No transport handshake |
| Delivery | Retransmits missing bytes and delivers them in order while the connection works | No built-in acknowledgments, retries, or ordering |
| Flow and congestion control | Both built in | Left to the protocol or application using UDP |
| Header size | At least 20 bytes | 8 bytes |

## How TCP handles missing data

The usual handshake synchronizes the initial sequence numbers for both directions.

```text
Client                         Server
  | --------- SYN -----------> |
  | <------ SYN + ACK -------- |
  | --------- ACK -----------> |
```

TCP numbers **bytes**. If a segment starts at `SEQ=100` and carries 50 bytes, it covers bytes 100–149. An acknowledgment of `ACK=150` means the receiver expects byte 150 next.

If bytes 150–199 go missing, the receiver can buffer later bytes. It waits for the gap to be filled before delivering those later bytes to the application. If recovery fails, the connection can fail. A TCP acknowledgment confirms receipt by the peer's TCP stack, not that the application processed the data.

Two mechanisms limit how much data the sender can have in flight.

- **Flow control** protects the receiver. Its advertised receive window reflects available buffer space.
- **Congestion control** protects the network. The sender adjusts its congestion window in response to network conditions.

For more detail, see [[01 TCP - поток байтов, надежность и сокеты|TCP streams and sockets]].

## Ports and headers

In `192.168.1.10:443`, the IP address identifies the host and `443` is the port. TCP and UDP have separate port spaces. A DNS server can listen on both TCP port 53 and UDP port 53.

| Common service | Port | Transport |
| --- | ---: | --- |
| SSH | 22 | TCP |
| DNS | 53 | UDP and TCP |
| HTTP/1.1 | 80 | TCP |
| [[NTP_Servers\|NTP]] | 123 | UDP |
| HTTPS | 443 | TCP for HTTP/1.1 and HTTP/2, UDP via QUIC for HTTP/3 |

Port ranges are **system** (0–1023, with 0 reserved), **user** (1024–49151), and **dynamic/private** (49152–65535).

The UDP header contains the source port, destination port, datagram length, and checksum. TCP also carries both ports and a checksum, plus sequence and acknowledgment numbers, a receive window, control flags, and optional fields.

| TCP flag | Purpose |
| --- | --- |
| `SYN` | Synchronize sequence numbers |
| `ACK` | Mark the acknowledgment number as valid |
| `FIN` | Signal that the sender has finished sending data |
| `RST` | Reset the connection |
| `PSH` | Request prompt delivery of buffered data to the receiving application |

## Choosing a transport

**Choose TCP** when missing bytes would make the result unusable. File transfers, database connections, email protocols, and many web APIs need an ordered stream.

**Choose UDP** when each message can stand alone or the application needs its own recovery policy. In live audio, a retransmitted packet may arrive after playback. Games, telemetry, device discovery, and DHCP also use datagrams.

**A smaller header does not guarantee lower latency.** Packet loss, message size, encryption, and recovery behavior all affect performance. [[04 QUIC и HTTP 3|QUIC]] runs over UDP and provides encrypted connections, congestion control, and multiple reliable streams. HTTP/3 uses these streams so a gap in one stream need not delay delivery on another.

## Sources

- [RFC 9293 — TCP](https://www.rfc-editor.org/rfc/rfc9293.html) and [RFC 768 — UDP](https://www.rfc-editor.org/rfc/rfc768.html)
- [RFC 9000 — QUIC](https://www.rfc-editor.org/rfc/rfc9000.html) and [RFC 9114 — HTTP/3](https://www.rfc-editor.org/rfc/rfc9114.html)
