---
title: "02. Generating Python Code from a gRPC Contract"
aliases:
  - "gRPC and Protobuf Code Generation"
tags:
  - grpc
  - python
  - protobuf
---

# 02. Generating Python Code from a gRPC Contract

A **`.proto` file** defines the contract shared by client and server. Follow a `GetUser` remote procedure call (RPC) to see how the compiler turns that contract into Python message classes, a client stub, and a base class for server handlers.

## Read the contract

A schema defines messages, numbered fields, enumerations, and nested types. Service declarations specify the RPC methods and which directions support streaming. This excerpt from `Code_examples/grpc_advanced/protos/demo/users/v1/users.proto` shows the types used to represent a user.

```proto
syntax = "proto3";

package demo.users.v1;

enum UserStatus {
  USER_STATUS_UNSPECIFIED = 0;
  USER_STATUS_ACTIVE = 1;
  USER_STATUS_BLOCKED = 2;
}

message Address {
  string country = 1;
  string city = 2;
}

message User {
  int64 id = 1;
  string name = 2;
  optional string email = 3;
  UserStatus status = 4;
  Address address = 5;
  repeated string roles = 6;
}
```

In `string name = 2;`, **2 identifies the field in the binary Protocol Buffers (Protobuf) encoding**. A decoder uses the field number to look up the meaning of the value in its own schema.

## Generate Python modules

From `Code_examples/grpc_advanced/`, run the compiler on the full schema with `grpcio-tools` installed. The full file also defines `GetUserRequest`, `GetUserResponse`, and `UserService`.

```bash
python -m grpc_tools.protoc \
  -Iprotos \
  --python_out=src \
  --pyi_out=src \
  --grpc_python_out=src \
  protos/demo/users/v1/users.proto
```

The path relative to `protos/` determines the output directory, `src/demo/users/v1/`.

| File | What it provides |
| --- | --- |
| `users_pb2.py` | Message classes, enum metadata, `DESCRIPTOR`, and binary encoding and decoding |
| `users_pb2.pyi` | Type information for editors and type checkers |
| `users_pb2_grpc.py` | `UserServiceStub`, `UserServiceServicer`, and `add_UserServiceServicer_to_server` |

When imported, `users_pb2.py` registers the serialized schema in a **descriptor pool**. Its `DESCRIPTOR` exposes runtime metadata about messages, field names, numbers and types, enums, and services.

## Work with messages

Start Python from `src/` so it can import the generated modules. Create a user and round-trip the message through bytes. gRPC normally handles these conversions for you.

```python
from demo.users.v1 import users_pb2, users_pb2_grpc
from demo.users.v1.users_pb2 import Address, GetUserRequest, GetUserResponse, User

user = users_pb2.User(
    id=1,
    name="Alice",
)
payload = user.SerializeToString()
user = users_pb2.User.FromString(payload)
```

### Field presence and collections

The declaration `optional string email = 3;` distinguishes an omitted email from an explicitly supplied empty string. Both read as `""`, but only the latter has presence.

```python
assert not user.HasField("email")
user.email = ""
assert user.HasField("email")
```

A `repeated` field accepts multiple values. An enum field takes a value from the generated enumeration.

```python
user.roles.append("admin")
user.roles.extend(["reader", "writer"])
user.status = users_pb2.USER_STATUS_ACTIVE
```

### Nested messages and copies

Pass an `Address` to the constructor or use `CopyFrom` to populate the field on an existing user.

```python
another_user = User(
    address=Address(
        country="Georgia",
        city="Tbilisi",
    )
)
address = another_user.address
user.address.CopyFrom(address)
```

Assignment gives you another reference to the same mutable message. To get an independent copy, allocate a new message and copy the contents.

```python
a = user
copy = users_pb2.User()
copy.CopyFrom(user)
```

When building a reply, `GetUserResponse(user=user)` already copies the nested message. You can skip the intermediate copy.

## Trace the generated RPC code

### Client stub

The client creates a proxy for the service using an existing channel.

```python
stub = users_pb2_grpc.UserServiceStub(channel)
```

Conceptually, the generated constructor binds the method path to the channel and chooses the conversions for each direction.

```python
self.GetUser = channel.unary_unary(
    "/demo.users.v1.UserService/GetUser",
    request_serializer=GetUserRequest.SerializeToString,
    response_deserializer=GetUserResponse.FromString,
)
```

### Server implementation and registration

The generator provides the `UserServiceServicer` base class. Implement the handler in a subclass and register an instance with the server.

```python
class UserService(users_pb2_grpc.UserServiceServicer):
    async def GetUser(self, request, context):
        ...  # Look up request.user_id and return a GetUserResponse.


users_pb2_grpc.add_UserServiceServicer_to_server(
    UserService(),
    server,
)
```

Registration maps the same path to the handler and the complementary conversions.

```text
/demo.users.v1.UserService/GetUser
    → servicer.GetUser
    request_deserializer = GetUserRequest.FromString
    response_serializer = GetUserResponse.SerializeToString
```

Each method also has a call type. The first component describes requests and the second describes responses. The four combinations are `unary_unary`, `unary_stream`, `stream_unary`, and `stream_stream`.

```text
GetUserRequest → serializer → Protobuf bytes → gRPC / HTTP/2 / TCP
    → deserializer → GetUserRequest → server handler
    → GetUserResponse → serializer → bytes back to the client
    → deserializer → GetUserResponse
```

## Evolve the schema

Give a new field a fresh number. Reusing a published number for a different purpose can cause older clients to misinterpret the data. If you remove `name`, reserve both its number and its name inside `User`.

```proto
reserved 2;
reserved "name";
```

Use `buf lint` to check schema style and structure. Use `buf breaking` to compare the contract with an earlier version and detect incompatible changes.

## Practice

After running the copy example, set `a.name = "Bob"`. Check that `user.name` becomes `"Bob"` while `copy.name` stays `"Alice"`. Only `a` and `user` refer to the same object.

---

[[01_gRPC_Overview|← Previous (01)]] · [[00_gRPC_Index|Course index]] · [[03_gRPC_Python_Server|Next (03) →]]
