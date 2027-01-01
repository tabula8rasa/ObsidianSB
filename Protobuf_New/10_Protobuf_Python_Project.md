---
title: "10 A Python Protobuf Project from Schema to TCP"
aliases:
  - "Protobuf Python Demo"
tags:
  - protobuf
  - python
  - tutorial
---

# 10 A Python Protobuf Project from Schema to TCP

Build a Python client and server that exchange a single `User` over TCP. First save Ann’s record to disk and read it back. Once that works, you can isolate any network errors from serialization errors.

## 1. Set up the project

Use Python 3.9 or later and a POSIX shell. Install Buf and the standalone `protoc` compiler on your `PATH`. The Buf configuration below calls `protoc` for Python generation. The Python package `grpcio-tools` also provides the compiler entry point used in earlier lessons.

```bash
mkdir -p protobuf-demo/proto/demo/users/v1 protobuf-demo/src
cd protobuf-demo
```

```bash
python -m venv .venv
source .venv/bin/activate

python -m pip install protobuf grpcio-tools
```

Run the remaining commands from `protobuf-demo/`. The project will have this layout after generation.

```text
protobuf-demo/
├── .venv/
├── proto/
│   └── demo/
│       └── users/
│           └── v1/
│               └── users.proto
├── generated/
├── src/
│   ├── local_demo.py
│   ├── tcp_client.py
│   └── tcp_server.py
├── buf.yaml
└── buf.gen.yaml
```

## 2. Define the user contract

Save the schema as `proto/demo/users/v1/users.proto`. The demo sends a bare `User`. The request and response types show how a lookup operation could wrap the same record.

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

message GetUserRequest {
  int64 user_id = 1;
}

message GetUserResponse {
  User user = 1;
}
```

## 3. Configure Buf and generate the Python module

In `buf.yaml`, restrict schema discovery to `proto/` so Buf skips the virtual environment. Use the `FILE` rules to check compatibility with earlier versions.

```yaml
version: v2

modules:
  - path: proto

lint:
  use:
    - STANDARD

breaking:
  use:
    - FILE
```

In `buf.gen.yaml`, select the Python generator and its output directory.

```yaml
version: v2

plugins:
  - protoc_builtin: python
    out: generated
```

```bash
buf lint
buf generate
```

Check that `generated/demo/users/v1/users_pb2.py` exists. Add the generated modules and scripts to Python’s search path for this shell.

```bash
export PYTHONPATH="$PWD/generated:$PWD/src"
```

The import `from demo.users.v1 import users_pb2` starts at the directory **above** `demo/`. Some packaging tools also require `__init__.py` files in the package directories.

## 4. Check a local round trip

Save this script as `src/local_demo.py`. It prints the original record, its hexadecimal bytes and the record read back from disk. The examples retain the original Russian console messages.

```python
from pathlib import Path

from demo.users.v1 import users_pb2


def create_user() -> users_pb2.User:
    return users_pb2.User(
        id=150,
        name="Ann",
        email="ann@example.com",
        status=users_pb2.USER_STATUS_ACTIVE,
        address=users_pb2.Address(
            country="Georgia",
            city="Tbilisi",
        ),
        roles=["user", "operator"],
    )


def main() -> None:
    user = create_user()

    payload = user.SerializeToString()

    print("Объект:")
    print(user)

    print("HEX:")
    print(payload.hex(" "))

    path = Path("user.bin")
    path.write_bytes(payload)

    restored = users_pb2.User.FromString(
        path.read_bytes()
    )

    print("Восстановленный объект:")
    print(restored)


if __name__ == "__main__":
    main()
```

> [!warning] Running this script replaces `user.bin` in the working directory.

```bash
python src/local_demo.py
```

Compare the two records. Both should show `id: 150`, `name: "Ann"`, the city `Tbilisi` and the roles `user` and `operator` in that order. The file contains just the serialized message. The next step adds a header for transport.

## 5. Read one frame on the server

Save the server as `src/tcp_server.py`. TCP can split a write across reads. `recv_exact` loops until it has all four header bytes, then repeats for the declared payload length. The server rejects lengths above 1,000,000 bytes before reading the body.

```python
import socket
import struct

from google.protobuf.message import DecodeError

from demo.users.v1 import users_pb2


HOST = "127.0.0.1"
PORT = 5000
HEADER_SIZE = 4
MAX_MESSAGE_SIZE = 1_000_000


def recv_exact(
    sock: socket.socket,
    size: int,
) -> bytes:
    chunks: list[bytes] = []
    received = 0

    while received < size:
        chunk = sock.recv(size - received)

        if not chunk:
            raise ConnectionError(
                "Соединение закрыто до получения "
                "всех ожидаемых данных"
            )

        chunks.append(chunk)
        received += len(chunk)

    return b"".join(chunks)


def receive_message(
    sock: socket.socket,
) -> users_pb2.User:
    header = recv_exact(sock, HEADER_SIZE)
    payload_size = struct.unpack("!I", header)[0]

    if payload_size > MAX_MESSAGE_SIZE:
        raise ValueError(
            f"Сообщение слишком большое: "
            f"{payload_size} байт"
        )

    payload = recv_exact(sock, payload_size)

    try:
        return users_pb2.User.FromString(payload)
    except DecodeError as exc:
        raise ValueError(
            "Получен некорректный Protobuf payload"
        ) from exc


def main() -> None:
    with socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM,
    ) as server:
        server.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1,
        )
        server.bind((HOST, PORT))
        server.listen()

        print(f"Сервер слушает {HOST}:{PORT}")

        connection, address = server.accept()

        with connection:
            print(f"Подключение: {address}")

            user = receive_message(connection)

            print("Получен пользователь:")
            print(user)


if __name__ == "__main__":
    main()
```

A closed connection during a read raises `ConnectionError`. A length above the limit or a payload that fails to decode raises `ValueError`. These checks distinguish three different failure points.

## 6. Send the record from a client

Save the client as `src/tcp_client.py`. The format `!I` encodes the **payload length alone** as an unsigned four-byte integer in network byte order. The receiver uses the same format to unpack it.

```python
import socket
import struct

from demo.users.v1 import users_pb2


HOST = "127.0.0.1"
PORT = 5000


def send_message(
    sock: socket.socket,
    user: users_pb2.User,
) -> None:
    payload = user.SerializeToString()
    header = struct.pack("!I", len(payload))
    sock.sendall(header + payload)


def main() -> None:
    user = users_pb2.User(
        id=150,
        name="Ann",
        email="ann@example.com",
        status=users_pb2.USER_STATUS_ACTIVE,
        address=users_pb2.Address(
            country="Georgia",
            city="Tbilisi",
        ),
        roles=["user", "operator"],
    )

    with socket.create_connection(
        (HOST, PORT),
        timeout=10,
    ) as sock:
        send_message(sock, user)

    print("Сообщение отправлено")


if __name__ == "__main__":
    main()
```

## 7. Run both ends

Start the server in the first terminal.

```bash
python src/tcp_server.py
```

Open a second terminal in `protobuf-demo/` and set up its environment before running the client.

```bash
source .venv/bin/activate
export PYTHONPATH="$PWD/generated:$PWD/src"
```

```bash
python src/tcp_client.py
```

The client reports that it sent the message. Verify delivery on the server by comparing the printed user with the local result from step 4. The server exits after one connection, so restart it for each test.

```text
users_pb2.User
    ↓ SerializeToString()
payload bytes
    ↓ struct.pack("!I", len(payload)) + payload
4-byte length prefix + payload
    ↓ socket.sendall()
TCP byte stream
    ↓ recv_exact(sock, 4), unpack the length, recv_exact(sock, length)
payload bytes
    ↓ User.FromString()
users_pb2.User
```

## 8. Add a field and check compatibility

Restart the server in the first terminal while it still uses the original module. Leave it waiting for a connection. In the second terminal, replace only the `User` declaration in `users.proto`. Keep fields 1 through 6 unchanged and assign the new optional field number 7.

```proto
message User {
  int64 id = 1;
  string name = 2;
  optional string email = 3;
  UserStatus status = 4;
  Address address = 5;
  repeated string roles = 6;
  optional string telegram = 7;
}
```

If your Git repository already has the original schema and Buf configuration on `main`, compare against that branch.

```bash
buf lint
buf breaking --against '.git#branch=main'
buf generate
```

In a standalone project without a Git baseline, run `buf lint` and `buf generate`. You can still test both directions.

**New reader, old file.** Read the original `user.bin` before running `local_demo.py` again.

```bash
python -c 'from demo.users.v1 import users_pb2 as pb; u = pb.User.FromString(open("user.bin", "rb").read()); print(u.id, u.HasField("telegram"))'
```

Expect `150 False`. The old writer supplied no value for field 7.

**Old reader, new writer.** Add `telegram="@ann",` to the client’s `User(...)` arguments and run it. The running server still knows fields 1 through 6 and prints Ann’s original details.

## Before using this pattern in production

- **Connections.** Set read and write timeouts, enforce size limits, support multiple frames per connection and shut down gracefully. Retry only operations that are safe to repeat.
- **Access.** Protect the connection with Transport Layer Security (TLS) or mutual TLS. Authenticate callers and authorize each operation.
- **Operations.** Record logs and metrics, and use a correlation ID to trace a request across services.
- **Compatibility.** Version the protocol and test old and new readers together. For remote procedure calls, consider gRPC to handle framing and the call lifecycle.

---

← [[09_Protobuf_Buf_Workflow|09 Buf workflow]] · [[00_Protobuf_Index|Course index]] · [[11_Protobuf_Troubleshooting|11 Troubleshooting]] →
