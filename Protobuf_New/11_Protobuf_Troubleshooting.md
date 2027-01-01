---
title: "11 Troubleshooting Protobuf in Python"
aliases:
  - "Protobuf Diagnostics"
tags:
  - protobuf
  - troubleshooting
  - python
---

# 11 Troubleshooting Protobuf in Python

Find the first step that fails. If Ann’s record survives a local round trip but fails over TCP, compare the bytes before changing the schema. If the application fails at import time, start with the generated module.

## Python imports and runtime versions

### Python raises `ModuleNotFoundError: user_pb2`

Locate the generated files and inspect the search path in the same environment that runs the application.

```bash
find . -name '*_pb2.py'
python -c "import sys; print('\n'.join(sys.path))"
```

If no file appears, generate the Python code. Otherwise, match the import to the directory tree. For `generated/demo/users/v1/users_pb2.py`, put `generated/` on `PYTHONPATH` and use `from demo.users.v1 import users_pb2`. A top-level `import user_pb2` expects a file with that exact name directly on the search path.

### The runtime rejects the generated code

A newer generator can produce code that requires a newer runtime. Check the installed Python package version.

```bash
python -c \
  "import google.protobuf; print(google.protobuf.__version__)"
```

If the runtime is too old and your dependency constraints permit an upgrade, run the following in the project environment.

```bash
python -m pip install -U protobuf
```

Repeat the import and pin compatible generator and runtime versions in the project.

## Field assignment and presence

### A numeric field raises `TypeError` or `ValueError`

For an integer field, check the Python type first. This assignment passes a string and raises `TypeError`.

```python
user.id = "123"
```

Convert numeric text before assigning it.

```python
user.id = int("123")
```

Even a Python integer can exceed the field’s range. This assignment raises `ValueError`.

```python
user.id = 10**100
```

Check the field’s width and signedness in the schema. For example, `int32` and `int64` are signed, while `uint64` is unsigned.

### `HasField()` raises an error

Consider this field in a standalone proto3 example.

```proto
string name = 1;
```

```python
user.HasField("name")
```

The field has **implicit presence**. Reading an omitted name and reading an explicitly supplied empty string both give `""`. Compare the value with the default if that distinction is irrelevant.

If the distinction matters, declare explicit presence and regenerate the code.

```proto
optional string name = 1;
```

Now `HasField("name")` returns `False` on a fresh message and `True` after assigning `""`.

### Direct assignment of a nested message fails

Python rejects replacing a submessage with another object.

```python
user.address = address
```

Copy its contents into the existing submessage or pass `address` to the parent constructor.

```python
user.address.CopyFrom(address)
```

## Transport and decoding

### A TCP read delivers only part of a message

```python
payload = sock.recv(4096)
```

Here `4096` is an upper bound. A read can return a partial message or include bytes from the next one. Read the length prefix, enforce a size limit and loop until you have exactly the declared number of bytes. See [[10_Protobuf_Python_Project#5. Read one frame on the server|the server’s recv_exact loop]].

### Parsing raises `DecodeError`

```python
from google.protobuf.message import DecodeError

try:
    message.ParseFromString(payload)
except DecodeError:
    ...
```

1. Compare the declared length with the number of payload bytes received. Check for an early disconnect, truncation or a length prefix accidentally passed to the parser.
2. Verify that the body contains binary Protobuf data. Compare it with the sender’s bytes to locate corruption.
3. Check the expected message type. A mismatched schema can cause parsing to fail, but it can also produce a plausible result.

### Parsing succeeds with the wrong type

A bare message carries field numbers and wire types. It omits the fully qualified message name. Two schemas can assign different meanings to the same bytes.

Choose the type from the endpoint, remote procedure call (RPC) method or topic. If one channel carries several types, use an envelope with an explicit discriminator, a `oneof` or `google.protobuf.Any`.

## Buf and compiler errors

### `buf lint` scans the virtual environment

A diagnostic path like this points into an installed dependency.

```text
.venv/lib/.../grpc_tools/_proto/...
```

If the module starts at the project root, Buf can pick up the bundled schemas. In `buf.yaml`, set the module root to the directory containing your own schemas.

```yaml
version: v2

modules:
  - path: proto
```

If the module must start at the root, use this alternative in the same v2 configuration.

```yaml
modules:
  - path: .
    excludes:
      - .venv
      - build
      - dist
```

### `cannot resolve message field name`

If the path ends in `descriptor.proto` inside `.venv`, exclude the environment first and rerun `buf lint`. If the error persists, check for conflicting copies of the well-known types and mismatched tool versions.

### A schema import fails

```text
File not found
Import was not found or had errors
```

Resolve each import relative to a compiler include directory. For example, take this declaration in `users.proto`.

```proto
import "company/common/v1/common.proto";
```

With `-I proto`, the file must exist at `proto/company/common/v1/common.proto`. Create the `generated/` output directory if needed, then compile from the project root.

```bash
protoc \
  -I proto \
  --python_out=generated \
  proto/company/users/v1/users.proto
```

### The compiler or descriptor pool reports a duplicate

```text
duplicate symbol
```

Check whether two files define the same package and message name, a file is loaded through two paths, or conflicting schema versions enter one `DescriptorPool`. Use a distinct package for each namespace and one canonical import path per file.

```proto
package company.users.v1;
```

## Compatibility and reproducible builds

### Old records change meaning after a schema edit

Compare field numbers, types, singular versus repeated fields, `oneof` membership and enum numbers. Also review the meaning of each value. A change from seconds to milliseconds can pass a binary compatibility check.

If the original schema is on `main`, run this check from the repository root.

```bash
buf breaking --against '.git#branch=main'
```

### Developers generate different code

Compare `protoc`, plugins, generator options, runtime versions and manual commands. Pin the toolchain, store options in `buf.gen.yaml` and run generation in continuous integration (CI). Publishing a versioned software development kit (SDK) gives consumers the same generated files.

### JSON differs from the expected representation

Check the ProtoJSON mapping before debugging the binary decoder. By default, field names use lower camel case, 64-bit integers appear as strings and known enum values appear by name. `Timestamp` and `Any` have special mappings. A round trip through JSON can discard unknown binary fields.

## Inspect a real payload

Use `user.bin` from [[10_Protobuf_Python_Project#4. Check a local round trip|the local demo]]. Compare the hexadecimal bytes at the sender and receiver after stripping any transport header.

```python
print(payload.hex(" "))
```

Without a schema, inspect field numbers and raw values. Substitute `user.bin` for `message.bin` when following the demo.

```bash
protoc --decode_raw < message.bin
```

With the schema, decode the same bytes as a specific message.

```bash
protoc \
  --decode=demo.users.v1.User \
  -I proto \
  proto/demo/users/v1/users.proto \
  < user.bin
```

**Check your result.** The raw output starts with `1: 150`. The schema-aware output starts with `id: 150` and includes `name: "Ann"`. If the application disagrees, inspect the schema embedded in its actual Python module.

```python
from google.protobuf import descriptor_pb2
from demo.users.v1 import users_pb2

descriptor = descriptor_pb2.FileDescriptorProto.FromString(
    users_pb2.DESCRIPTOR.serialized_pb
)

print(descriptor)
```

Find `User` under `message_type` and verify that `id` is field 1. After the extension in lesson 10, the regenerated descriptor also lists `telegram` as field 7, even if the file predates that change.

## Diagnostic checklist

- [ ] Confirm the expected message type.
- [ ] Verify that the full payload arrived.
- [ ] Check the framing and declared length on stream transports.
- [ ] Compare the writer’s and reader’s schema versions.
- [ ] Check the generated code against the installed runtime.
- [ ] Verify the schema and Python import paths.
- [ ] Check that Buf skips `.venv`.
- [ ] Compare field numbers with the original contract.
- [ ] Compare field types and their meaning.
- [ ] Check whether a JSON conversion discarded unknown fields.

---

← [[10_Protobuf_Python_Project|10 Python project]] · [[00_Protobuf_Index|Course index]]
