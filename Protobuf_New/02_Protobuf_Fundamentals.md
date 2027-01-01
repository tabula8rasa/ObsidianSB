---
title: "02 Protobuf Fundamentals"
aliases:
  - "How Protocol Buffers Work"
tags:
  - protobuf
  - serialization
  - architecture
---

# 02 Protobuf Fundamentals

**Serialization** converts structured data into bytes that can travel over a network. **Deserialization** turns those bytes back into structured data. Follow one user record to see which steps Protobuf handles and which belong to the application.

## From a dictionary to a message

Suppose a Python service holds this record in memory.

```python
user = {
    "id": 150,
    "name": "Ann",
    "email": "a@b",
}
```

A network carries bytes. To send Ann's record, the service needs an encoding the receiver understands. With Protobuf, the two services agree on a schema. Start with a version that carries only the ID and name.

```proto
syntax = "proto3";

message User {
  int64 id = 1;
  string name = 2;
}
```

### How the schema becomes Python code

1. Save the human-readable schema in `user.proto`. It defines the message type, field types, and field numbers.
2. Run the compiler, `protoc`, with the Python generator. This command assumes the standalone compiler is on your path.

   ```bash
   protoc --python_out=. user.proto
   ```

3. Install the Python runtime in the environment that will import the generated module.

   ```bash
   python -m pip install protobuf
   ```

4. Import `user_pb2.py`. The runtime uses **descriptors**, the generated descriptions of the schema, to build the message classes.

```python
import user_pb2

message = user_pb2.User(id=user["id"], name=user["name"])
payload = message.SerializeToString()

received = user_pb2.User()
received.ParseFromString(payload)
print(received.id, received.name)
```

```text
150 Ann
```

The **wire format** specifies how to encode field numbers and values in a compact binary representation. The runtime checks assigned types, writes the bytes, and parses them on receipt. Ann's email stayed in the dictionary because this schema has no email field.

### How a generated message differs from a dataclass

```python
user = user_pb2.User(id=1, name="Alex")
```

The constructor looks familiar if you've used Python dataclasses. The generated class inherits from `google.protobuf.message.Message`. Its descriptor determines the available fields, so you cannot add arbitrary attributes. The runtime supplies specialized containers, serialization methods, and rules for nested messages and **presence**, the ability to tell whether a field was set.

## Who delivers the bytes?

```text
Python User
    ↓ Protobuf serialization
bytes
    ↓ HTTP / TCP / Kafka / gRPC
bytes
    ↓ Protobuf deserialization
Java User / Go User / Python User
```

| Technology | Responsibility |
| --- | --- |
| Protobuf | Data representation and binary encoding |
| TCP | Reliable, ordered byte stream |
| HTTP | Requests, responses, routes, and headers |
| Kafka | Event storage and delivery |
| gRPC | Remote procedure calls, HTTP/2 framing for the transport, message boundaries, and status codes |
| Transport Layer Security (TLS) | Encryption of the connection |

Your application or its libraries select the IP address and port, open TCP connections, construct HTTP requests, and choose Kafka topics. If you use TCP directly, you also need a rule for finding message boundaries in the stream.

Protobuf leaves compression, encryption, access control, and business rules to other layers. For instance, the schema permits a negative `int64` ID. If your system requires a positive ID, the application must enforce that rule.

## How different languages and versions interoperate

The same `User` definition can generate Python, Java, and C++ classes and a Go struct. Each language exposes its own interface to the same binary contract.

Keep the schema in one version-controlled source shared by the services. Deployments can still run different, compatible versions. Suppose the receiver uses the two-field schema above and the sender adds Ann's email.

```proto
message User {
  int64 id = 1;
  string name = 2;
  string email = 3;
}
```

The old receiver can read fields `1` and `2`. Field `3` is unknown to it. The following change would break the contract by assigning an existing number a new type and meaning.

```proto
// Original declaration
int64 id = 1;

// Incompatible replacement
string email = 1;
```

## When to choose Protobuf

| Requirement | Practical fit |
| --- | --- |
| Services and mobile clients share a versioned schema | Generate types for each client, including clients that use gRPC. |
| Event-driven systems exchange commands or events | Encode messages for Kafka or another broker. |
| Applications store small structured records, configuration, or internal metadata | Keep the schema available to readers of the stored bytes. |
| People edit documents by hand, or a public API has no client libraries | A human-readable format is easier to inspect and edit. |
| Data has a fully dynamic structure, or readers cannot obtain a schema | Readers have little shared structure to use for decoding. |
| Payloads contain large videos or files | Store the content separately and send a reference. |
| Analysts query tables directly with SQL | Use a representation the query engine can read directly. |

## Practice

The new service sends all three of Ann's fields over a persistent TCP connection. Which values can the old service read, and how does it know where the next record begins?

**Check your result.** The old service can read `150` and `"Ann"`. Its generated class has no `email` attribute. Both services must agree on framing, such as a length prefix, so the receiver can pass exactly one record at a time to the parser.

---

← [[01_Protobuf_Overview|01 Overview]] · [[00_Protobuf_Index|Course index]] · [[03_Protobuf_Messages_And_Fields|03 Messages and fields]] →
