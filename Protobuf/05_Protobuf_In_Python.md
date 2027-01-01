---
title: "05 Working with Protobuf in Python"
aliases:
  - "Python Protobuf Message API"
tags:
  - protobuf
  - python
  - api
---

# 05 Working with Protobuf in Python

Use the `User` class from lesson 04 to build a message, inspect its fields, and round-trip it through bytes. The key decision when reading data into an existing object is whether to replace its contents or merge the incoming fields.

## 1. Create a typed message

These two forms create equivalent messages.

```python
import user_pb2

user = user_pb2.User()
user.id = 1
user.name = "Alex"

user = user_pb2.User(id=1, name="Alex")
```

The runtime enforces the schema's types and ranges. Try each failing assignment separately.

```python
user.unknown_field = 10  # AttributeError
user.id = 10             # Valid int64
user.id = "10"           # TypeError
user.id = 10**100        # ValueError for int64
```

A string can satisfy the schema and still fail a business rule. For example, `user.email = "не email"` succeeds. Validate the email format separately in application code or with a validator.

## 2. Write and read bytes

```python
user = user_pb2.User(id=1, name="Alex")
payload: bytes = user.SerializeToString()
size = user.ByteSize()
assert size == len(payload)

if user.ByteSize() > 1_000_000:
    raise ValueError("Сообщение слишком большое")
```

To enforce the limit before allocating the payload, move the size check above serialization. For repeatable output within a given implementation, use `payload = user.SerializeToString(deterministic=True)`. Different languages or runtime versions can still produce different bytes.

| Operation | Effect |
| --- | --- |
| `user.SerializeToString()` | Encode the message as bytes. |
| `user.ByteSize()` | Compute the encoded size in bytes. |
| `user_pb2.User.FromString(payload)` | Return a new message. |
| `user.ParseFromString(payload)` | Clear the existing object and read the bytes into it. |
| `user.MergeFromString(payload)` | Merge the encoded fields into the current object. |
| `target.CopyFrom(source)` | Replace the target's contents with a copy of the source. |
| `base.MergeFrom(patch)` | Merge another message of the same type into the base. |

Compare two receivers that already have an email address.

```python
user = user_pb2.User(email="a@b")
user.ParseFromString(payload)
print(user.HasField("email"))

user = user_pb2.User(email="a@b")
user.MergeFromString(payload)
print(user.HasField("email"))

restored = user_pb2.User.FromString(payload)
assert restored.name == "Alex"
```

```text
False
True
```

The payload has no email field. Parsing clears the previous email, while merging leaves it intact.

## 3. Copy, merge and clear fields

`target.CopyFrom(source)` has the same effect as `target.Clear()` followed by `target.MergeFrom(source)`. When merging two objects, the field kind determines what survives.

| Field in the source | Effect on the target |
| --- | --- |
| Present scalar | Overwrites the old value. An implicit scalar at its default is skipped. |
| Repeated field | Appends the source elements. |
| Singular nested message | Merges its fields recursively. |
| Different active `oneof` member | Clears the old member and selects the incoming one. |

```python
base = user_pb2.User(id=1, roles=["user"], email="a@b")
patch = user_pb2.User(id=0, roles=["admin"], phone="555")
base.MergeFrom(patch)
print(base.id, list(base.roles), base.WhichOneof("contact"))
```

```text
1 ['user', 'admin'] phone
```

Here `id` uses implicit presence, so assigning `0` on the patch cannot clear the existing `1`. To reset it directly, call `base.ClearField("id")`.

## 4. Check presence and the active contact

**Presence** tells you whether a field was set, even when its value equals the default. Consider this separate schema fragment, where `email` uses `optional`.

```proto
message User {
  string name = 1;
  optional string email = 2;
  Address address = 3;
}
```

Both `email` and `address` support `HasField()`. In lesson 04, `email` also supports this check because it belongs to `oneof contact`. Continue using the module from that lesson.

```python
user = user_pb2.User()
print(user.WhichOneof("contact"))
user.email = ""
print(user.HasField("email"), user.WhichOneof("contact"))
user.ClearField("email")
user.phone = "555"
print(user.WhichOneof("contact"))
user.ClearField("contact")
print(user.WhichOneof("contact"))
```

```text
None
True email
phone
None
```

`user.HasField("name")` raises `ValueError` because `name` is an implicit scalar. Repeated fields and maps also lack individual presence checks. Inspect their length instead.

```python
print(user.HasField("address"))
user.settings.SetInParent()
print(user.HasField("settings"))
user.Clear()
```

```text
False
True
```

`SetInParent()` marks an empty nested message as present. `Clear()` resets the entire message. The separate `IsInitialized()` check tests whether all required fields are set, mainly for proto2. A typical proto3 message such as this one returns `True` even when empty.

## 5. Work with containers and nested values

### Repeated scalars

The runtime manages `repeated string roles` through a list-like container. Delete an element while the container still has entries.

```python
user.roles.append("admin")
user.roles.extend(["operator", "manager"])
user.roles.insert(0, "user")
user.roles.remove("operator")
role = user.roles.pop()
del user.roles[0]
print(role, list(user.roles))
user.roles.clear()
```

```text
manager ['admin']
```

### Repeated messages

`Order` has an `int64 id`. Use `add()` to create a child directly inside `repeated Order orders`. Appending an existing object copies it.

```python
order = user.orders.add()
order.id = 100
user.orders.add(id=200)

source = user_pb2.Order(id=300)
user.orders.append(source)
source.id = 400
print([order.id for order in user.orders])
```

```text
[100, 200, 300]
```

### Maps

`map<string, int32> counters` accepts string keys and 32-bit integer values.

```python
user.counters["views"] = 10
user.counters.update({"likes": 3, "comments": 5})

for key, value in user.counters.items():
    print(key, value)

del user.counters["likes"]
user.counters.clear()
```

### Singular messages and enums

Set a nested field directly. To replace the whole `Address`, use `CopyFrom()`. Direct assignment such as `user.address = address` raises an error for this message type.

```python
user.address.city = "Tbilisi"
address = user_pb2.Address(city="Tbilisi")
user.address.CopyFrom(address)

user.status = user_pb2.USER_STATUS_ACTIVE
name = user_pb2.UserStatus.Name(user.status)
value = user_pb2.UserStatus.Value("USER_STATUS_ACTIVE")
print(name, value)
```

```text
USER_STATUS_ACTIVE 1
```

## 6. Inspect the schema and the instance

`DESCRIPTOR` lists all declared fields. Look up `email` by name or by its number in the lesson 04 schema.

```python
descriptor = user_pb2.User.DESCRIPTOR
print(descriptor.full_name)
for field in descriptor.fields:
    print(field.name, field.number)

field = descriptor.fields_by_name["email"]
assert field is descriptor.fields_by_number[3]
```

`ListFields()` returns `(FieldDescriptor, value)` pairs for the populated fields of one instance.

```python
user = user_pb2.User(id=1, name="Alex")
for descriptor, value in user.ListFields():
    print(descriptor.name, descriptor.number, value)
```

```text
id 1 1
name 2 Alex
```

## 7. Convert to JSON or debug text

ProtoJSON defines a specific mapping to JSON. For instance, the `int64` value `1` becomes a decimal string.

```python
from google.protobuf.json_format import MessageToDict, MessageToJson, Parse

json_text = MessageToJson(user)
restored = user_pb2.User()
Parse(json_text, restored)
data = MessageToDict(user)
assert data["id"] == "1"
```

An older reader can retain unknown fields from a newer binary message. A proxy that forwards messages should usually preserve them. Calling `user.DiscardUnknownFields()` deliberately removes them, and a JSON round trip can also lose them.

For debugging, print the message or get its text representation explicitly. Use `SerializeToString()` when the receiver expects binary data.

```python
from google.protobuf import text_format

print(user)
text = text_format.MessageToString(user)
```

```text
id: 1
name: "Alex"
```

## Practice

Repeat the merge in section 3 with `base.CopyFrom(patch)`. Predict the ID, roles and active contact before printing them. The copy should have ID `0`, only the `admin` role and `phone` as the active contact. Copying clears the old ID and roles before applying the patch.

---

← [[04_Protobuf_Python_Code_Generation|04 Python code generation]] · [[00_Protobuf_Index|Course index]] · [[06_Protobuf_Wire_Format|06 Wire format]] →
