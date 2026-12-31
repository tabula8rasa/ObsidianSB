---
title: "Lesson 13. Designing Distributed Applications"
aliases:
  - "Distributed Application Design"
  - "Communication in Distributed Systems"
tags:
  - software-architecture
  - distributed-systems
  - rpc
  - rest
  - grpc
---

# Lesson 13. Designing Distributed Applications

Learn to choose how services exchange messages and to reason about what happens when a reply never arrives. If an order service creates order `42` and its reply gets lost, the client sees a timeout even though the order exists.

## Lecture notes

### The fallacies of distributed computing

A **distributed system** consists of nodes that exchange messages to work with shared resources. Six common assumptions can undermine a design.

| Assumption | What to plan for |
| --- | --- |
| The network is reliable. | Requests or replies can disappear. |
| Latency is zero. | Each round trip adds time to checkout. |
| Bandwidth is infinite. | Large responses compete with other traffic. |
| The network is secure. | Services need to authenticate callers and protect messages. |
| The topology stays fixed. | A service may move to a different address. |
| Data transfer is free. | Sending data uses resources and may incur network charges. |

### How nodes communicate

- A **remote procedure call (RPC)** lets a client invoke a remote function using syntax similar to a local call. Client and server stubs handle the message exchange. The caller still needs a timeout and a policy for retrying failed calls.
- **Remote method invocation (RMI)** applies RPC to objects. A call can pass remote object references and propagate exceptions back to the caller.
- A **message queue** lets a producer send a message to an intermediary. A consumer can process it asynchronously.
- **Representational State Transfer (REST)** is an architectural style commonly implemented over the Hypertext Transfer Protocol (HTTP). Clients use standard methods to interact with resources. Statelessness means each request carries the information needed to process it. The server can still store resources such as order `42`.

### Technologies for implementing an interface

| Technology | Role |
| --- | --- |
| Protocol Buffers (protobuf) | Google's compact binary serialization format identifies fields by number. Keeping field numbers stable helps older readers interpret newer messages. |
| gRPC | An RPC framework that typically uses protobuf and HTTP/2. It supports unary calls with one request and one reply, as well as streaming in either or both directions. |
| Simple Object Access Protocol (SOAP) and Web Services Description Language (WSDL) | SOAP uses Extensible Markup Language (XML) for messages. WSDL describes service operations and message formats in detail. This combination is common in enterprise systems and can produce verbose messages and contracts. |
| ASP.NET Web API | A framework for building HTTP services with controllers that can expose REST interfaces. |

## Additional commentary

### Why a timeout leaves the outcome uncertain

A simple local function usually returns or throws an exception quickly. A similar-looking RPC also involves serialization, network delays, and the possibility of a partial failure. One service can continue working while another becomes unreachable.

Suppose the client sends `POST /orders` and times out. The request might never have reached the server. Alternatively, the service might have saved order `42` before the network failed. The client sees the same timeout in both cases. Retrying blindly can create a second order.

Even a fast network can slow down or become unavailable. Plan for these failures during design. Different nodes may temporarily disagree about an order's status, and a queue may deliver the same message more than once.

### Choosing an interface for orders

A REST interface can express the order lifecycle using standard HTTP methods.

| Request | Operation in this service |
| --- | --- |
| `GET /orders/42` | Retrieve order `42`. |
| `POST /orders` | Create an order with a server-assigned identifier. |
| `PUT /orders/42` | Replace the representation of order `42`. |
| `DELETE /orders/42` | Remove order `42`. |

Choose REST when clients benefit from a resource-oriented HTTP interface. Choose gRPC for service calls that need a strict schema and efficient binary messages. These approaches address different needs and can coexist in one application.

A queue reduces **temporal coupling** when work can wait. For example, the order service can enqueue a confirmation after saving order `42`. The email service can process it when it comes back online.

## Practice

The client retries `POST /orders` after a timeout. Design a way for the service to recognize a retry even when the client never received the order number. Test it by dropping the first reply after the service saves the order.

> [!question]- Check your answer
> Have the client generate an idempotency key before the first attempt and reuse it for the retry. Store the key and the order together in one transaction, enforcing uniqueness for that client and key. The same request with the same key should return order `42` again. Verify that the database contains only one order.

---

[[12_Software_Architecture_Git|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[14_Software_Architecture_Distributed_System_Patterns|Next lesson]]
