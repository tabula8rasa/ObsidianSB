---
title: "02 HTTP/1.0 and HTTP/1.1"
aliases:
  - "HTTP/1.0 vs HTTP/1.1"
  - "Persistent Connections and HTTP Pipelining"
tags:
  - http
  - tcp
  - networks
  - protocols
---

# 02 HTTP/1.0 and HTTP/1.1

HTTP/1.1 makes **connection reuse** the default. Follow a browser loading an image, a stylesheet, and a script to see which delays reuse removes and why a large response can still hold up the page.

## One request and one response

The **Hypertext Transfer Protocol (HTTP)** defines how an application requests a resource and how a server responds. The request identifies a [[HTTP_Request_Methods|method]] such as `GET`, `POST`, `PUT`, or `DELETE` and a target such as the path `/cat.jpg`. The response carries a status code. Both messages can include headers and a body.

A typical HTTP/1.0 client opened a TCP connection and sent one request.

```http
GET /cat.jpg HTTP/1.0
Host: example.com

```

The server returned the image and ordinarily closed the connection.

```http
HTTP/1.0 200 OK
Content-Type: image/jpeg
Content-Length: 53242

<binary body>
```

The status code `200` indicates success. The placeholder represents 53,242 bytes of JPEG data. The start line and headers are readable text even when the body is binary.

## Why opening connections costs time

A page may need HTML, stylesheets, JavaScript, images, fonts, and several API calls. Opening a fresh connection for each resource repeats the setup work.

```text
HTTP/1.x     HTTP → TCP → IP
HTTPS        HTTP → TLS → TCP → IP     (for HTTP/1.x)
```

In a conventional TCP handshake, the client and server synchronize their sequence numbers (`SYN`) and acknowledge each other's numbers (`ACK`).

```text
Client                           Server
SYN ------------------------------->
    <--------------------- SYN + ACK
ACK ------------------------------->
```

The client typically waits one network round trip before sending ordinary application data. With HTTPS, the endpoints also negotiate **Transport Layer Security (TLS)** to protect the exchange. Repeating these handshakes adds latency and consumes resources on both ends.

## How HTTP/1.1 reuses a connection

HTTP/1.0 implementations could opt into persistence with a keep-alive extension. HTTP/1.1 assumes a connection can be reused unless a peer signals `Connection: close`, message framing requires closure, or the connection ends for another reason.

```text
Typical HTTP/1.0
TCP #1    GET /a → response A → close
TCP #2    GET /b → response B → close
TCP #3    GET /c → response C → close

Persistent HTTP/1.1
TCP #1    GET /a → response A → GET /b → response B → GET /c → response C
```

The second and third exchanges can begin without another TCP or TLS handshake.

### How long does a connection stay open?

HTTP/1.1 sets no universal lifetime. A connection might last seconds, tens of seconds, or minutes. A server with a 60-second **idle timeout** can close a connection after a minute of inactivity. An active connection may last much longer.

The client, server, reverse proxy, or load balancer can each close a connection they manage. Network failures can also interrupt reuse. A client taking an idle connection from a pool must be prepared for the peer to have closed it.

### How does the receiver find the next message?

On a persistent connection, waiting for the socket to close would prevent reuse. HTTP has to tell the receiver where each message ends. Consider a request with a JSON body.

```http
POST /users HTTP/1.1
Host: example.com
Content-Type: application/json
Content-Length: 15

{"name":"Ilya"}
```

The blank line ends the headers. The receiver then reads exactly 15 body bytes. If the sender includes a trailing line feed (`\n`) in the body, the length becomes 16. A receiver expecting 16 bytes when only 15 were sent may wait for more data or consume the first byte of the next request.

TCP delivers the serialized bytes in order. Only the HTTP parser can interpret a start line such as `GET /users HTTP/1.1`, recognize headers, and apply the [[05_HTTP_Message_Framing|message framing rules]] to the body.

## Why a stylesheet can wait behind an image

Suppose the browser needs `/large.jpg`, `/style.css`, and `/app.js` from the same origin. In a sequential exchange on one connection, the browser waits for each response before sending the next request.

```text
GET /large.jpg   ████████████████████████████████
GET /style.css                                   ██
GET /app.js                                        ███
```

The stylesheet might be essential for rendering the page, yet the browser cannot even request it on this connection until the image finishes.

### Pipelining lets requests go ahead

HTTP/1.1 **pipelining** allows the client to send multiple requests before receiving their responses.

```text
Client → server    GET /a     GET /b     GET /c
Server → client    [      response A       ][B][C]
```

The server must send the responses in request order. Even if B and C are ready immediately, both must wait for A. This is **HTTP/1.1 head-of-line blocking**. It can happen even when TCP delivers every byte without loss. Pipelining saw limited adoption in browsers.

### Multiple connections allow parallel downloads

Browsers historically opened several TCP connections to one origin, meaning the same scheme, host, and port.

```text
TCP #1 → resource A
TCP #2 → resource B
TCP #3 → resource C
TCP #4 → resource D
```

Each connection can deliver its own response independently. Each also needs a socket, kernel buffers, congestion-control state, and its own TCP handshake, plus TLS setup for HTTPS. This increases the load on both client and server.

[[03_HTTP_2_Streams_And_Multiplexing|HTTP/2 multiplexing]] lets one connection carry interleaved parts of independent responses. HTTP/1.1 persistence saves setup time, but responses on that connection still take turns.

## Practice

A browser sends pipelined requests for `/large.jpg`, `/style.css`, and `/app.js` in that order over one established HTTPS connection using HTTP/1.1. The server has both small files ready while it is still sending the image. Can the stylesheet finish first? How many additional TCP handshakes do the two small files require?

> [!success]- Check your answer
> The stylesheet must follow the image on this connection. Both small files reuse the established connection, so they require zero additional handshakes. A separate connection would allow the stylesheet to finish independently.

---

[[01_HTTP_TCP_Byte_Streams_And_Sockets|← Lesson 01]] · [[00_HTTP_Index|Course index]] · [[03_HTTP_2_Streams_And_Multiplexing|Lesson 03 →]]
