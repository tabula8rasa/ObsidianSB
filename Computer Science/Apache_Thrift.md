---
title: "Apache Thrift"
aliases:
  - "Apache Thrift"
  - "Thrift"
tags:
  - thrift
  - rpc
  - serialization
  - idl
  - distributed-systems
---

# Apache Thrift

**Apache Thrift** lets services written in different languages share data types and make remote procedure calls (RPCs). A Python client can call `getUser(1)` on a Java server because both use code generated from the same `.thrift` file.

## What the contract defines

Thrift’s interface definition language (IDL) describes the data, methods, and errors that both sides understand. In `user.thrift`, a lookup returns a `User` or raises `UserNotFound`.

```thrift
namespace py user_api

struct User {
    1: i64 id,
    2: string name,
    3: optional string email
}

exception UserNotFound {
    1: i64 id,
    2: string message
}

service UserService {
    User getUser(1: i64 id) throws (1: UserNotFound error)
}
```

Read `3: optional string email` from left to right. The number identifies the field within `User`, `optional` allows the sender to omit it, and `string` tells the reader how to decode the value. The name `email` becomes an attribute in Python. Method arguments and declared exceptions have their own field IDs, so each list can start at `1`.

### Choosing a data type

| What you need to express                        | Thrift type          | Example                                                                      |
| ----------------------------------------------- | -------------------- | ---------------------------------------------------------------------------- |
| A signed integer of a known width               | `i16`, `i32`, `i64`  | `i64 id`                                                                     |
| Text or raw bytes                               | `string`, `binary`   | `string name`, `binary avatar`                                               |
| Ordered items, unique items, or key-value pairs | `list`, `set`, `map` | `list<User>`, `set<string>`, `map<i64, User>`                                |
| Several fields that belong together             | `struct`             | A `User` with an ID and a name                                               |
| One of several named integer values             | `enum`               | A status such as `ACTIVE` or `BLOCKED`                                       |
| One of several alternative fields               | `union`              | A preferred contact method holding either an email address or a phone number |
| An error with structured details                | `exception`          | `UserNotFound` with the requested ID and a message                           |

A `.thrift` file can define data types alone. Adding a `service` tells the compiler to generate code for remote calls as well.

## What the compiler generates

Run the compiler once for each target language. For Python, the `namespace py user_api` declaration sets the package name.

```bash
thrift --gen py user.thrift
```

Under `gen-py/user_api/`, two files do most of the work.

- `ttypes.py` defines `User` and `UserNotFound`, including how to read and write their fields.
- `UserService.py` defines the **client** that sends calls and the **processor** that dispatches incoming calls to a handler.

You write the **handler**. It decides where to look up users and when to raise `UserNotFound`. Keep it outside `gen-py/` so regenerating the contract leaves your application logic intact.

## How a call travels through Thrift

1. **Client.** Calling `client.getUser(1)` creates a request with the method name, a sequence ID, and an argument containing the user ID.
2. **Protocol and transport.** The protocol encodes the request. The transport writes the bytes to the connection.
3. **Processor.** The server reads the method name, decodes the arguments, and invokes `handler.getUser(1)`.
4. **Reply.** The processor writes the result with the request’s sequence ID. The client decodes the reply and returns a `User` or raises the declared exception.

The user ID identifies a record. The sequence ID associates a reply with a call. Two calls for the same user can have different sequence IDs.

### Protocol and transport settings

The **protocol** determines how a value becomes bytes. The **transport** determines where those bytes go and how they are grouped.

| Component | What it does |
| --- | --- |
| `TBinaryProtocol` | Encodes integer values such as `i64` at a fixed width. A field header carries the type and field ID. |
| `TCompactProtocol` | Uses variable-length integers and compact field headers. Small integer values often take fewer bytes. |
| `TJSONProtocol` | Represents Thrift messages as JSON, including Thrift type information. |
| `TSocket` | Reads and writes a TCP byte stream. |
| `TBufferedTransport` | Batches small reads and writes without changing the message format. |
| `TFramedTransport` | Prefixes each frame with its byte length so the receiver knows how much to read. |

**Both ends must agree on the protocol and framing.** Buffering can be a local choice. If only the sender uses framing, the receiver may try to decode the length prefix as the start of the RPC message. Check these settings first when a connection opens but the first call fails to decode.

> [!example]- Run the lookup locally in Python
> Save the contract above as `user.thrift`. With the Thrift compiler on your path and the Python `thrift` package installed, run `thrift --gen py user.thrift`. Save both scripts beside the contract.
>
> **server.py**
>
> ```python
> from thrift.protocol import TBinaryProtocol
> from thrift.server import TServer
> from thrift.transport import TSocket, TTransport
> from user_api import UserService
> from user_api.ttypes import User, UserNotFound
>
> class UserHandler:
>     def getUser(self, user_id):
>         if user_id != 1:
>             raise UserNotFound(id=user_id, message="User not found")
>         return User(id=1, name="Ilya", email="ilya@example.com")
>
> server = TServer.TSimpleServer(
>     UserService.Processor(UserHandler()),
>     TSocket.TServerSocket(host="127.0.0.1", port=9090),
>     TTransport.TBufferedTransportFactory(),
>     TBinaryProtocol.TBinaryProtocolFactory(),
> )
> server.serve()
> ```
>
> **client.py**
>
> ```python
> from thrift.protocol import TBinaryProtocol
> from thrift.transport import TSocket, TTransport
> from user_api import UserService
> from user_api.ttypes import UserNotFound
>
> socket = TSocket.TSocket("127.0.0.1", 9090)
> transport = TTransport.TBufferedTransport(socket)
> client = UserService.Client(TBinaryProtocol.TBinaryProtocol(transport))
> transport.open()
> try:
>     for user_id in (1, 2):
>         try:
>             print(client.getUser(user_id).name)
>         except UserNotFound as error:
>             print(error.message, error.id)
> finally:
>     transport.close()
> ```
>
> Start `PYTHONPATH=gen-py python server.py` in one terminal. Run `PYTHONPATH=gen-py python client.py` in another from the same directory. The client prints two lines.
>
> ```text
> Ilya
> User not found 2
> ```
>
> The second call shows that the client can read the missing ID directly from the exception. Stop the server with `Ctrl+C`.

## What the caller can infer

A **declared exception** such as `UserNotFound` means the server replied with a specific application error. The caller can inspect `error.id` and handle the missing record.

A **timeout** leaves the outcome uncertain. The request may still be in progress, or the server may have finished and the reply arrived too late. Retrying a lookup is usually safe. Retrying a write can repeat its effects.

A normal `void` method still sends a reply on completion. With `oneway void recordVisit(1: i64 id)`, the client sends the request and waits for no reply. A successful send gives the caller no confirmation that the server recorded the visit.

## How to evolve a contract

Suppose the first version of `User` had only `id` and `name`. Version two adds `3: optional string email`. With Binary or Compact, the two versions can coexist during a rollout.

| Sender → reader | What happens |
| --- | --- |
| New server → old client | The client sees an unknown field ID, uses its encoded type to skip the value, and keeps reading. |
| Old server → new client | The reply omits field `3`. The Python client sees `user.email` as `None`. |
| New server → new client | The client can distinguish an omitted email from an explicitly sent empty string. |

**Keep field IDs and types stable.** Renaming `name` to `displayName` while keeping ID `2` and type `string` preserves the binary representation. Code that accesses `user.name` still needs to change after regeneration.

- Add new fields as `optional` with fresh IDs. Never reuse a retired ID, since an old reader could interpret the new value as the old field.
- A `required` field must be present. Adding one can make older messages unreadable, and removing one can break older readers.
- An unmarked field such as `2: string name` follows Thrift’s default rules. Readers tolerate absence, but how writers treat unset values can vary by language binding. Use `optional` when absence has a specific meaning.

## References

[Thrift concepts](https://thrift.apache.org/docs/concepts) · [IDL reference](https://thrift.apache.org/docs/idl) · [Type system](https://thrift.apache.org/docs/types.html) · [Python tutorial](https://thrift.apache.org/tutorial/py.html) · [[Apache Thrift|Original Russian note]]
