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
namespace java com.example.users

struct User {
    1: i64 id,
    2: required string name,
    3: optional string email
}

exception UserNotFound {
    1: i64 id,
    2: string message
}

service UserLookup {
    User getUser(1: i64 id) throws (1: UserNotFound error)
}

service UserService extends UserLookup {
    oneway void recordVisit(1: i64 id)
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

A `.thrift` file can define data types alone. If several services share `User`, you can move the struct to `common.thrift`, add `include "common.thrift"` at the top of `user.thrift`, and change the return type to `common.User`. The prefix comes from the included file’s name.

**Service inheritance** lets you reuse a set of methods. Here, `UserService extends UserLookup` gives a `UserService` client both `getUser` and `recordVisit`. A `UserLookup` client exposes only `getUser`. The server can implement both methods in one handler.

## What the compiler generates

Each `namespace` sets the package for one target language. The same contract generates Python code in `user_api` and Java code in `com.example.users`. These names affect imports in application code. Inside the IDL, an included type still uses its file prefix, such as `common.User`.

Generate Python code for the single-file contract above. If you split out `common.thrift`, add `-r` before `--gen` to generate code for included files too.

```bash
thrift --gen py user.thrift
```

Look in `gen-py/user_api/` for the generated types and services.

- `ttypes.py` defines `User` and `UserNotFound`, including how to read and write their fields.
- `UserLookup.py` defines the **client** and **processor** for `getUser`. The client sends calls and the processor dispatches them to a handler.
- `UserService.py` extends those classes with `recordVisit`.

You write the **handler**. It decides where to look up users and when to raise `UserNotFound`. Keep it outside `gen-py/` so regenerating the contract leaves your application logic intact.

**How much of the handler contract does Thrift check?** With the Thrift 0.19.0 Python generator, `UserService.Iface` shows the expected methods, but `UserService.Processor(handler)` accepts an object without checking its method signatures. A missing `getUser` or a method that takes the wrong number of arguments can go unnoticed until the first lookup. In both cases, the processor sends the client a generic `TApplicationException` with code `INTERNAL_ERROR`. The server log shows the underlying Python error.

The generated code handles argument decoding and result encoding. It cannot tell whether the returned user matches the requested ID. Test both the handler’s business rules and the full call through the generated client. For example, check that `getUser(1).id == 1` and that `getUser(2)` raises `UserNotFound` for the sample data.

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
>     def __init__(self):
>         self.visits = []
>
>     def recordVisit(self, user_id):
>         self.visits.append(user_id)
>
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
>             user = client.getUser(user_id)
>             print(user.name)
>             client.recordVisit(user.id)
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

After a successful lookup, the example calls `client.recordVisit(user.id)`. An ordinary `void` call still waits for a reply confirming completion. With **`oneway`**, the client returns after sending the request. The server sends no reply, so the client cannot tell whether the handler appended the ID to `self.visits`.

A `oneway` method must return `void` and cannot declare exceptions with `throws`. The send itself can still fail. Use `oneway` for events where missing a visit is acceptable. If the caller needs confirmation, use a regular call.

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
- An unmarked field such as `1: i64 id` follows Thrift’s default rules. Readers tolerate absence, but how writers treat unset values can vary by language binding. Use `optional` when absence has a specific meaning.
