---
title: "04 Protobuf Code Generation in Python"
aliases:
  - "How user_pb2.py Works"
tags:
  - protobuf
  - python
  - protoc
  - descriptor
---

# 04 Protobuf Code Generation in Python

Generate `user_pb2.py` from `user.proto` and trace how `import user_pb2` makes `user_pb2.User` available. The compiler embeds a description of the schema in the module. The Python runtime uses that description to build the message classes.

```text
user.proto → FileDescriptorProto → user_pb2.py → import → user_pb2.User
```

## 1. Define a user

Save this as `user.proto`. The next two lessons use the same file. Start with `id` and `name`, then use the remaining fields to explore the Python API.

```proto
syntax = "proto3";

package demo.v1;

enum UserStatus {
  USER_STATUS_UNSPECIFIED = 0;
  USER_STATUS_ACTIVE = 1;
}

message Address {
  string city = 1;
}

message Settings {}

message Order {
  int64 id = 1;
}

message User {
  int64 id = 1;
  string name = 2;
  oneof contact {
    string email = 3;
    string phone = 4;
  }
  Address address = 5;
  repeated string roles = 6;
  repeated Order orders = 7;
  map<string, int32> counters = 8;
  UserStatus status = 9;
  Settings settings = 10;
}
```

## 2. Generate the module and type stubs

The compiler (`protoc`) reads the schema and generates source files. At execution time, the `protobuf` package creates messages, checks field values, manages descriptors, and converts messages to and from bytes.

If you have a standalone compiler, run these commands in the directory containing `user.proto` with your Python environment active.

```bash
protoc --version
python -m pip install protobuf
protoc \
  -I. \
  --python_out=. \
  --pyi_out=. \
  user.proto
```

Alternatively, `grpcio-tools` bundles a compiler you can invoke through Python.

```bash
python -m pip install grpcio-tools
python -m grpc_tools.protoc \
  -I. \
  --python_out=. \
  user.proto
```

Both commands search the current directory (`-I.`) and generate `user_pb2.py` there. Add `--pyi_out=.` to the second command if you also want the type stubs.

| File | Consumer |
| --- | --- |
| `user_pb2.py` | Python imports this module when the application runs. |
| `user_pb2.pyi` | Editors and static type checkers read these declarations. Python can run the module without them. |

The `_pb2` suffix dates back to the second version of the Python Protobuf API. Even a `proto3` file produces this suffix.

## 3. Follow the import

Try this before opening the generated file.

```python
import user_pb2

print(user_pb2.User)
user = user_pb2.User(id=1)
print(user.id)
```

```text
<class 'user_pb2.User'>
1
```

You may find no `class User:` declaration in the module. This simplified excerpt shows how the class gets into the module namespace. The ellipsis and byte literal stand in for compiler output. Details vary by generator version.

```python
from google.protobuf import descriptor as _descriptor
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf import runtime_version as _runtime_version
from google.protobuf import symbol_database as _symbol_database
from google.protobuf.internal import builder as _builder

_runtime_version.ValidateProtobufRuntimeVersion(...)
_sym_db = _symbol_database.Default()
DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(
    b"\n\nuser.proto..."
)
_globals = globals()
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, _globals)
_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, "user_pb2", _globals)
```

1. In modules with a version check, `ValidateProtobufRuntimeVersion` checks whether the installed runtime supports the generated code.
2. `AddSerializedFile` reads the embedded bytes as a `FileDescriptorProto`. They describe the file, package, messages and fields. The values of a particular user appear only when you create an instance.
3. The pool registers the schema and returns its `FileDescriptor` as `DESCRIPTOR`.
4. The builder exposes message and enum descriptors in the module namespace.
5. It constructs the Python classes and binds names such as `User` in `globals()`.
6. The symbol database registers those classes so a type name such as `demo.v1.User` can resolve to `user_pb2.User`. Applications rarely need to access this registry directly.

If import fails after regeneration, the generated code may require a newer runtime. Check the version in the environment that runs the application and use a compatible compiler and runtime.

```bash
python -c "import google.protobuf; print(google.protobuf.__version__)"
```

## 4. Inspect the schema

A **descriptor** describes a schema element. Compare `user_pb2.DESCRIPTOR` (the file), `user_pb2.User.DESCRIPTOR` (the message type), and `user_pb2.User(id=1)` (one instance).

| Descriptor type | Describes |
| --- | --- |
| `FileDescriptor` | A complete `.proto` file |
| `Descriptor` | A message type |
| `FieldDescriptor` | One field |
| `EnumDescriptor` | An enumeration |
| `ServiceDescriptor` | A service |
| `MethodDescriptor` | A remote procedure call (RPC) method |

The default `DescriptorPool` indexes descriptors by fully qualified Protobuf name. Import the module first so the pool knows the schema.

```python
import user_pb2
from google.protobuf import descriptor_pool
from google.protobuf.message import Message

pool = descriptor_pool.Default()
descriptor = pool.FindMessageTypeByName("demo.v1.User")
print(issubclass(user_pb2.User, Message))
print(user_pb2.User.DESCRIPTOR.full_name)
print(descriptor is user_pb2.User.DESCRIPTOR)
```

```text
True
demo.v1.User
True
```

To read the description embedded in the module, decode the file descriptor's serialized bytes.

```python
from google.protobuf import descriptor_pb2

proto = descriptor_pb2.FileDescriptorProto.FromString(
    user_pb2.DESCRIPTOR.serialized_pb
)
print(proto)
```

Selected lines from the output show how the compiler recorded `id`.

```text
name: "user.proto"
package: "demo.v1"
message_type {
  name: "User"
  field {
    name: "id"
    number: 1
    type: TYPE_INT64
  }
}
syntax: "proto3"
```

## 5. Keep generated files reproducible

**Edit `user.proto`.** The next compiler run overwrites manual edits to `user_pb2.py`. Check schema compatibility, regenerate the files, then update the application.

A larger project can separate the schema, generated modules and application code.

```text
project/
├── proto/
│   └── company/
│       └── users/
│           └── v1/
│               └── users.proto
├── generated/
├── src/
├── buf.yaml
└── buf.gen.yaml
```

Teams can generate modules during the build, commit them to the repository, or publish them as a separate software development kit (SDK) package.

## Practice

Predict the first two field names and numbers, then inspect the descriptors. Older runtimes expose `field.label` directly. The fallback below reads the same label from the serialized schema.

```python
schema = next(m for m in proto.message_type if m.name == "User")
labels = {f.number: f.label for f in schema.field}
for field in user_pb2.User.DESCRIPTOR.fields:
    print(field.name, field.number, field.type,
          getattr(field, "label", labels[field.number]))
```

The first two rows start with `id 1` and `name 2`. Changing `user.id` changes the instance value while the descriptor still assigns field number `1` to `id`.

---

← [[03_Protobuf_Messages_And_Fields|03 Messages and fields]] · [[00_Protobuf_Index|Course index]] · [[05_Protobuf_In_Python|05 Working with messages]] →
