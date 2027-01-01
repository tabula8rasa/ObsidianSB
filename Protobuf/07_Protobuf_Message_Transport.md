---
title: "07 Transporting Protobuf Messages"
aliases:
  - "Protobuf Message Transport"
  - "Protobuf Framing"
tags:
  - protobuf
  - networking
  - grpc
  - kafka
  - http
---

# 07 Transporting Protobuf Messages

**Protobuf serializes a message into bytes and parses those bytes on receipt.** To send a `User`, choose a transport, decide how the receiver will find the end of the message, and agree on the type it should parse.

## From a Python object to the receiver

The application chooses the message and destination. The Protobuf runtime produces the payload. For a network request over TCP, the transport library hands the bytes to the operating system, the TCP/IP stack delivers them, and the receiving library returns bytes to the application. Once the receiver has one complete payload, its Protobuf runtime can reconstruct the object.

A file is the simplest way to see this division of responsibilities. Start with a generated `User` class and a `user` instance. Writing the file replaces its previous contents.

```python
from pathlib import Path

payload = user.SerializeToString()
Path("user.bin").write_bytes(payload)
```

Read back the entire file as one message.

```python
payload = Path("user.bin").read_bytes()
user = User.FromString(payload)
```

Here the end of the file marks the end of the payload. A long-lived connection needs another rule.

## Framing messages on a TCP stream

Transmission Control Protocol (TCP) delivers an ordered byte stream. Consider two writes on a connected socket.

```python
sock.sendall(message1)
sock.sendall(message2)
```

One `recv()` might return part of `message1`, all of `message1` plus part of `message2`, or both messages together. **Framing** gives the receiver a way to recover the original boundaries.

### Send a length prefix

Agree on a four-byte unsigned length in network byte order, followed by exactly that many payload bytes. The length excludes the prefix itself.

```python
import struct

payload = user.SerializeToString()
frame = struct.pack("!I", len(payload)) + payload
sock.sendall(frame)
```

### Read the header and body separately

Even the four-byte header may arrive in pieces. Keep reading until the requested count is complete. An empty read before that point means the connection closed early.

```python
def recv_exact(sock, size: int) -> bytes:
    chunks = []
    received = 0

    while received < size:
        chunk = sock.recv(size - received)

        if not chunk:
            raise ConnectionError(
                "Соединение закрылось раньше времени"
            )

        chunks.append(chunk)
        received += len(chunk)

    return b"".join(chunks)
```

Import `struct` on the receiving side too. Check the declared size **before** reading the body. This example accepts up to one million bytes per message.

```python
import struct

length_bytes = recv_exact(sock, 4)
message_size = struct.unpack("!I", length_bytes)[0]
if message_size > 1_000_000:
    raise ValueError("Слишком большое сообщение")

payload = recv_exact(sock, message_size)
user = User.FromString(payload)
```

## Transports that provide boundaries

### HTTP

Send one serialized message as the request body. The server framework delivers the complete body as `bytes` when the handler reads it in full.

```python
import requests

payload = user.SerializeToString()

response = requests.post(
    "https://service.internal/users",
    data=payload,
    headers={
        "Content-Type": "application/protobuf",
    },
    timeout=10,
)
response.raise_for_status()
```

HTTP supplies a URL, method, headers, body framing and response status. For example, HTTP/1.1 can use `Content-Length` or chunked transfer encoding. The content type identifies the encoding. The route can identify the schema.

```text
POST /users/create → CreateUserRequest
POST /users/get    → GetUserRequest
```

### Kafka

Use one record per event. The producer writes the serialized bytes as the record value.

```python
event = UserCreatedEvent(
    user_id=100,
    name="Alex",
)

producer.send(
    "users.created.v1",
    value=event.SerializeToString(),
)
```

A consumer subscribed to this topic can parse each value directly.

```python
for record in consumer:
    event = UserCreatedEvent.FromString(
        record.value
    )
```

The producer and consumer can agree on a type per topic, use a header or envelope, or consult a schema registry.

```text
users.created.v1 → UserCreatedEvent
users.deleted.v1 → UserDeletedEvent
```

### RabbitMQ and other brokers

Put the Protobuf payload in the message body. The following metadata illustrates how an application can describe it using message properties or headers.

```text
content_type = application/protobuf
message_type = company.users.v1.UserCreatedEvent
schema_version = ...
```

### gRPC

The [Protobuf schema language](https://protobuf.dev/reference/protobuf/proto3-spec/#service_definition) defines both `service` and `rpc`. Here the `GetUser` method names its request and response types. You can compile this declaration with plain `protoc` even if you never use gRPC.

```proto
service UserService {
  rpc GetUser(GetUserRequest)
      returns (GetUserResponse);
}
```

In Python, `protoc --python_out` records the service in the generated module’s descriptor. The [gRPC Python plugin](https://grpc.io/docs/languages/python/generated-code/) generates a client stub and a server interface. Once you have a stub connected to a channel, call its method directly. It invokes the serializer for you.

```python
request = GetUserRequest(user_id=100)
response = stub.GetUser(request)
```

```text
GetUserRequest → Protobuf bytes → gRPC frame → HTTP/2
    → gRPC server → deserialization → GetUserRequest
```

| Responsibility | Protobuf | gRPC |
| --- | --- | --- |
| Contract | Declares messages, services, methods and their request and response types | Uses those declarations to generate client and server code |
| Data exchange | Encodes and decodes bytes, including offline | Frames and transports unary or streaming calls over HTTP/2 |
| Destination | Needs no network address | Manages connections through a channel |
| Application interface | Provides generated message classes | Provides client stubs and server interfaces |
| Call lifecycle | Has no RPC status | Handles metadata, deadlines and status codes |

## Choosing a type for a shared channel

A raw Protobuf payload normally omits the message type name. When the route, topic or method leaves the type open, make the choice explicit in the schema. The following definitions are alternatives.

### A type name and raw bytes

```proto
message Envelope {
  string type = 1;
  bytes payload = 2;
}
```

The application has to match `type` to a parser. The schema cannot enforce that the bytes match the declared type.

### A self-describing wrapper with `Any`

```proto
import "google/protobuf/any.proto";

message Envelope {
  google.protobuf.Any payload = 1;
}
```

`Any` stores a type URL and a serialized payload. Pack the user into a generated `Envelope` instance.

```python
from google.protobuf.any_pb2 import Any

envelope = Envelope()
envelope.payload.Pack(user)
```

The receiver still needs the corresponding message definition. Check the descriptor before unpacking.

```python
if envelope.payload.Is(User.DESCRIPTOR):
    user = User()
    envelope.payload.Unpack(user)
```

### A fixed set of variants with `oneof`

```proto
message Event {
  oneof payload {
    UserCreated user_created = 1;
    UserDeleted user_deleted = 2;
  }
}
```

Prefer `oneof` for a closed set of events. Each alternative has a concrete generated type, and at most one can be set at a time.

## Protecting the transport and diagnosing failures

Protobuf provides no encryption. Use Transport Layer Security (TLS) or HTTPS, with mutual TLS (mTLS) where services must authenticate each other. Authenticate callers, authorize operations, set timeouts, limit request rates and message sizes, and validate input.

| Failure | What to check |
| --- | --- |
| Network | Did the connection fail or time out? |
| Framing | Did the receiver get a valid header and all declared bytes? |
| Deserialization | Can the selected parser decode the complete payload? |
| Business validation | Do the decoded values satisfy the application rules? |

Handle malformed bytes at the parsing step. A successful parse alone cannot prove that the sender used the expected type or supplied valid business data.

```python
from google.protobuf.message import DecodeError

try:
    user = User.FromString(payload)
except DecodeError as exc:
    raise ValueError(
        "Некорректный Protobuf payload"
    ) from exc
```

## Practice

Send two framed users with different IDs in one `sendall()` call. Run the header and body reader twice on the receiving socket.

**Check your result.** The first read should yield only the first ID and leave the next header untouched. The second should yield the second ID. A header declaring `1_000_001` bytes should trigger `ValueError` before any body read.

---

← [[06_Protobuf_Wire_Format|06 Wire format]] · [[00_Protobuf_Index|Course index]] · [[08_Protobuf_Schema_Evolution|08 Schema evolution]] →
