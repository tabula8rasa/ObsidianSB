---
title: "Types of APIs and How They Work"
aliases:
  - "API Types"
  - "API Communication Patterns"
tags:
  - api
  - architecture
---

# Types of APIs and How They Work

An **application programming interface (API)** defines how software components interact. To choose an approach, ask who initiates the exchange, what the participants need to send, and how long they need to stay connected.

Consider a delivery app. A customer opens an order, a payment provider confirms the charge, and a courier shares a live location. These interactions have different requirements even though they all concern the same order.

![[Pasted image 20260605013352.png|800]]
## At a glance

| Approach | What crosses the boundary? | Example in a delivery app |
| --- | --- | --- |
| REST | A representation of a resource | A customer checks an order’s status. |
| SOAP | A structured message governed by a contract | A carrier accepts a shipment booking. |
| gRPC | A remote call with typed messages | The checkout service requests a delivery quote. |
| GraphQL | A selection of fields and the corresponding data | A mobile screen loads the order, shop name, and arrival estimate together. |
| Webhook | An event sent to a registered destination | A payment provider confirms a charge. |
| WebSocket | Messages in either direction over an open connection | The courier sends coordinates and receives route changes. |
| WebRTC | Live media or data between peers | The courier calls the customer through the app. |

## Interfaces for data and operations

### REST

**Representational State Transfer (REST)** is an architectural style built around resources. Each order has an address. A client can retrieve a representation of the order, often in JSON (JavaScript Object Notation), and use standard HTTP methods to request changes.

REST requires **stateless requests**. Each request carries the context needed to process it. The server can store the order in a database without having to remember which screen the customer visited before asking for it.

- **Advantages.** Standard HTTP semantics make requests easy to inspect. Caches can reuse eligible responses, such as a public restaurant menu. Any server with access to the necessary data can handle the next request.
- **Limitations.** A fixed response may include fields a mobile screen never displays. If the screen also needs the shop and courier, the client may need several requests or the server may need a dedicated resource for that view.

### SOAP

**SOAP**, originally short for Simple Object Access Protocol, defines how systems structure and process messages in Extensible Markup Language (XML). An envelope contains an optional header for metadata and a required body for the message. A SOAP fault describes an error in a standard form.

A carrier can publish a **Web Services Description Language (WSDL)** document describing booking operations, message types, and service endpoints. SOAP commonly travels over HTTP and also supports other transports.

- **Advantages.** A formal contract lets both parties generate clients and validate messages. Partners can agree on additional standards for message signatures and encryption, such as WS-Security.
- **Limitations.** XML envelopes add overhead. Both parties must support the same extensions and coordinate incompatible contract changes. Reliable delivery and transaction guarantees require additional mechanisms.

### gRPC

**gRPC** is a framework for remote procedure calls (RPCs). A service defines methods and message types, typically using Protocol Buffers (Protobuf). Generated clients expose those methods to callers. The checkout service can ask for a delivery quote without assembling the network message itself.

Native gRPC uses HTTP/2, which lets multiple calls share one connection. The [four call patterns](https://grpc.io/docs/what-is-grpc/core-concepts/) differ in how many messages each side sends.

| Call pattern | Client sends | Server sends |
| --- | --- | --- |
| Unary | One request | One response |
| Server streaming | One request | A stream of updates |
| Client streaming | A stream of messages | One response |
| Bidirectional streaming | A stream of messages | An independent stream of messages |

- **Advantages.** Generated types catch many interface mismatches during development. Compact binary messages and streaming suit frequent exchanges between services.
- **Limitations.** Binary traffic takes more tooling to inspect. Browser clients usually need an adaptation such as gRPC-Web. A remote call can time out even after the server completes the operation, so retries require care.

See [[05 - gRPC - Четыре типа RPC и streaming|The four gRPC call patterns]] for a closer look at streaming.

### GraphQL

**GraphQL** is a query language and execution model for typed APIs. The server publishes a schema of available fields and relationships. A client selects the fields it needs, and the response follows that selection.

A customer might request only the order status and arrival estimate. A support agent can request the same order with its items, payment details, and delivery history. Queries read data, mutations request changes, and subscriptions deliver updates over time.

- **Advantages.** Different screens can use the same schema and retrieve related data in one request. Tools can validate field selections against the schema before execution.
- **Limitations.** One client request can trigger many database queries. Servers need to control query cost and check access to requested fields. Caching arbitrary selections takes more work than caching a response at a stable resource address.

## Events, live messages, and media

### Webhooks

A **webhook** is an HTTP request triggered by an event. The receiving application registers a callback address. When a payment succeeds, the provider sends a notification to that address, usually with an HTTP POST request.

- **Advantages.** The shop learns about payments without repeatedly asking the provider for updates. Neither side needs to maintain a permanent connection between events.
- **Limitations.** The receiver must be reachable and verify the sender. Delivery and retry policies vary by provider. Events can arrive late, out of order, or more than once.

**Idempotent processing** means that processing the same notification twice has the same effect as processing it once. A repeated payment event should never dispatch a second courier.

### WebSocket

**WebSocket** is a protocol for two-way messaging over a persistent connection. After an opening handshake, either side can send text or binary messages whenever it has something to report.

A courier can send location updates while the dispatch service sends route changes over the same connection. Neither side has to wait for the other to ask.

- **Advantages.** An open connection avoids repeated requests for updates and supports frequent exchanges with low delay.
- **Limitations.** Servers must manage many live connections and route messages to the right clients. After a disconnect, the application must decide whether to replay missed updates or fetch the latest state. WebSocket provides no automatic history.

### WebRTC

**Web Real-Time Communication (WebRTC)** provides APIs and protocols for live audio, video, and data channels between peers. The app first uses a separate **signaling** channel to exchange connection details. A WebSocket connection can serve this purpose.

The peers try to establish a working network path. If firewalls or network address translation prevent a direct connection, a relay server can forward the traffic.

- **Advantages.** WebRTC handles media negotiation and adapts transmission to changing network conditions. A direct connection can reduce delay and server bandwidth use during a call.
- **Limitations.** The application still needs signaling and often relay infrastructure. Large group calls commonly require a media server because sending a separate video stream to every participant consumes substantial upload bandwidth.

## Source

The [original overview video](https://www.youtube.com/watch?v=pBASqUbZgkY) introduces the seven approaches. The delivery example and trade-off analysis expand on that overview.
