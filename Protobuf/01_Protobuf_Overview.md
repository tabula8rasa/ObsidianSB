---
title: "01 Protobuf Overview"
aliases:
  - "Protobuf кратко"
  - "Protobuf Quick Start"
tags:
  - protobuf
  - cheatsheet
  - python
---

# 01 Protobuf Overview

**Protocol Buffers (Protobuf)** lets you describe a message once and generate code for Python, Java, Go, C++, and other languages. In this quick start, you'll turn a Python `User` into bytes and read the same fields back.

```text
message → bytes → transport → bytes → message
```

## 1. Install the Python tools

Run these commands in a working directory where you can create files. The `protobuf` package provides the runtime and `grpcio-tools` includes the compiler.

```bash
python -m pip install protobuf grpcio-tools
```

## 2. Define the message in `user.proto`

```proto
syntax = "proto3";

package demo.v1;

message User {
  int64 id = 1;
  string name = 2;
  optional string email = 3;
}
```

The numbers identify fields. For example, `3` identifies the email field. You supply the actual address when you create a user.

## 3. Generate the Python module

```bash
python -m grpc_tools.protoc \
  -I. \
  --python_out=. \
  user.proto
```

Check the current directory for the generated module.

```text
user_pb2.py
```

## 4. Create a user and serialize it

Run the next two Python examples in the same script or interpreter session, alongside `user_pb2.py`.

```python
import user_pb2

user = user_pb2.User(
    id=1,
    name="Alex",
    email="alex@example.com",
)

payload: bytes = user.SerializeToString()

print(payload)
print(payload.hex(" "))
```

Both lines show the same bytes. The second prints each byte as two hexadecimal digits.

## 5. Read the message back

```python
received_user = user_pb2.User()
received_user.ParseFromString(payload)

print(received_user.id)
print(received_user.name)
print(received_user.email)
```

You should see the original values.

```text
1
Alex
alex@example.com
```

To create and populate a new instance in one step, use the class method.

```python
received_user = user_pb2.User.FromString(payload)
```

## 6. Send the bytes

Protobuf handles conversion between objects and bytes. Your application opens the connection and chooses how to deliver the payload, for example through TCP, HTTP, gRPC, or Kafka.

With a connected TCP socket, this call writes the payload.

```python
sock.sendall(payload)
```

> [!warning] TCP carries a stream of bytes
> A single read can return part of a message or several messages together. When sending multiple messages, agree on a framing rule such as a length prefix and send it before each payload.

For HTTP, use the request body. This example assumes you've imported `requests` and set the endpoint `url`.

```python
requests.post(
    url,
    data=payload,
    headers={"Content-Type": "application/protobuf"},
)
```

## Practice

Omit `email` when constructing Alex's message, then repeat the round trip. Compare it with a second run using `email=""`. Check `received_user.HasField("email")` after each run.

**Check your result.** Both runs print an empty third line. The presence check returns `False` for the omitted field and `True` for the explicitly empty string because the schema declares `email` as `optional`.

A receiver can use a different programming language or a different version of the schema. Both sides need a **compatible binary contract** with stable field numbers, compatible types, and the same meaning for shared fields.

---

[[00_Protobuf_Index|Course index]] · [[02_Protobuf_Fundamentals|02 Fundamentals]] →
