---
title: "03 Protobuf Messages and Fields"
aliases:
  - "Proto3 Schema Reference"
tags:
  - protobuf
  - proto
  - schema
---

# 03 Protobuf Messages and Fields

Learn to read a `.proto` declaration and choose field types, numbers, and presence rules that express what your application needs to know. Start with a user whose email may be missing.

```proto
syntax = "proto3";

package company.users.v1;

message User {
  int64 id = 1;
  string name = 2;
  optional string email = 3;
}
```

- `syntax` selects the schema language. These examples use proto3. New projects can also use Protobuf Editions.
- `package` defines a Protobuf namespace. The full type name is `company.users.v1.User`. In Python, the source file path and code generation settings determine the module path independently of this namespace.
- `message` declares a structured type. Each field has a type, a name, and a number.

Later examples show independent schemas. When a snippet reuses `User` or a field number, treat it as a separate example. The Python snippets assume you've generated the corresponding classes.

## Read a field declaration

```proto
optional string email = 3 [deprecated = true];
```

| Part | Meaning |
| --- | --- |
| `optional` | One value with explicit presence |
| `string` | Value type |
| `email` | Name used in generated code |
| `3` | Field number used in the binary encoding |
| `[deprecated = true]` | Option marking the field as deprecated |

### Assign stable field numbers

Binary messages identify fields by **number**. Each number must be unique within its message and fall between `1` and `536870911` inclusive. Protobuf reserves `19000` through `19999`. Prefer numbers `1` through `15` for frequently used fields because their tags take one byte.

Keep every published number stable. Reordering declarations preserves the binary meaning of these two fields because their numbers stay the same.

```proto
message User {
  string name = 2;
  int64 id = 1;
}
```

### Retire fields safely

Mark a field as deprecated while existing clients still use it. This option allows reads and writes to continue.

```proto
string old_login = 3 [deprecated = true];
```

After removal, reserve the number to prevent reuse. Reserve the name in a separate statement.

```proto
message User {
  reserved 3;
  reserved "old_login";

  int64 id = 1;
}
```

A single statement can reserve several numbers and inclusive ranges.

```proto
reserved 4, 7, 10 to 20;
```

## Choose a scalar type

| Protobuf | Python | Encoding or use |
| --- | --- | --- |
| `double` | `float` | 64-bit floating point |
| `float` | `float` | 32-bit floating point |
| `int32`, `int64` | `int` | Signed variable-length integer (varint). Small positive values are compact, negative values are costly. |
| `uint32`, `uint64` | `int` | Unsigned varint for nonnegative values |
| `sint32`, `sint64` | `int` | ZigZag encoding followed by a varint, efficient for small values of either sign |
| `fixed32`, `fixed64` | `int` | Unsigned values, always 4 or 8 bytes respectively |
| `sfixed32`, `sfixed64` | `int` | Signed values, always 4 or 8 bytes respectively |
| `bool` | `bool` | `true` or `false` |
| `string` | `str` | UTF-8 text |
| `bytes` | `bytes` | Arbitrary binary data |

Choose the width that covers the required range. For mostly small positive integers, start with `int32` or `int64`. Use unsigned types when negative values are invalid. For frequent negative values near zero, prefer `sint32` or `sint64`. For consistently large unsigned values, consider `fixed32` or `fixed64`.

## Distinguish missing values from defaults

Consider the following fields in a fresh schema.

```proto
message User {
  string name = 1;
  optional string email = 2;
  repeated string roles = 3;
  map<string, string> attributes = 4;
}
```

A singular field holds at most one value. A plain proto3 scalar such as `name` has **implicit presence**. Reading it gives the same result whether the sender omitted it or explicitly assigned the default. An `optional` scalar tracks **explicit presence**.

```python
user = User()
print(user.name)  # ""
print(user.HasField("email"))
user.email = ""
print(user.HasField("email"))
```

The first line is blank. The two presence checks then print the following values.

```text
False
True
```

Use `optional` when omission has its own meaning. For example, an update might leave an omitted email unchanged and clear an explicitly empty email.

### Defaults in Python

| Field type | Value when unset |
| --- | --- |
| Numeric | `0` |
| `bool` | `False` |
| `string` | `""` |
| `bytes` | `b""` |
| Enum | Member numbered `0` |
| `repeated` | Empty container |
| `map` | Empty map |

Proto3 rejects custom defaults such as this declaration.

```proto
int32 retries = 1 [default = 3]; // Invalid in proto3
```

Declare `optional int32 retries = 1;` and apply the default in application code. This preserves an explicit zero.

```python
retries = config.retries if config.HasField("retries") else 3
```

## Store collections

A `repeated` field holds zero or more values in order. Use the generated container's methods to add roles.

```python
user.roles.append("admin")
user.roles.extend(["operator", "manager"])
```

A `map` associates keys with values. Use it when the key identifies an entry and iteration order has no significance.

```python
user.attributes["department"] = "IT"
```

Map keys can be integers, booleans, or strings. Messages, floating-point types, `bytes`, and enums cannot be keys. Avoid relying on the order of map entries.

## Compose messages and define nested types

To share an address across several types, declare `Address` at the top level and use it as a field type.

```proto
message Address {
  string city = 1;
  string street = 2;
}

message User {
  int64 id = 1;
  Address address = 2;
}
```

Set a field directly on the embedded message.

```python
user.address.city = "Tbilisi"
```

To copy an existing address into the field, use `CopyFrom`.

```python
address = Address(city="Tbilisi")
user.address.CopyFrom(address)
```

If only `User` needs the type, you can nest its declaration inside `User`. This changes how you refer to the type itself.

```proto
message User {
  message Address {
    string city = 1;
  }

  int64 id = 1;
  Address address = 2;
}
```

```python
address = user_pb2.User.Address(city="Tbilisi")
```

## Represent choices

### Use an enum for named values

In proto3, the first enum member must have number `0`. Give it a neutral meaning so an omitted status does not accidentally mark a user as active. Prefix the values with the enum name to avoid naming conflicts.

```proto
enum UserStatus {
  USER_STATUS_UNSPECIFIED = 0;
  USER_STATUS_ACTIVE = 1;
  USER_STATUS_BLOCKED = 2;
}

message User {
  UserStatus status = 1;
}
```

```python
user.status = user_pb2.USER_STATUS_ACTIVE
```

### Use `oneof` for mutually exclusive fields

A `oneof` group can have zero or one active field. Assigning a new member clears the previous one.

```proto
message User {
  oneof contact {
    string email = 1;
    string phone = 2;
  }
}
```

```python
user.email = "a@example.com"
user.phone = "+995..."
print(user.WhichOneof("contact"))
```

```text
phone
```

The phone assignment cleared `email`. On a fresh message, `WhichOneof("contact")` returns `None`.

## Configure field options

Alongside `deprecated`, field options can control JSON names, binary encoding, and annotations for external tools.

```proto
string user_name = 1 [json_name = "username"];
```

The ProtoJSON representation uses `username`. The binary field number stays `1`.

```proto
repeated int32 values = 1 [packed = false];
```

Proto3 packs repeated numeric values by default, writing several values together under one tag. Setting `packed = false` disables that encoding for this field.

```proto
string email = 1 [
  (validate.rules).string.email = true
];
```

This custom option needs an imported option definition and a tool that understands the annotation. The standard runtime alone does not validate email addresses.

## Organize schemas by domain

### Keep related messages together

A single `users.proto` can define a user and the requests and responses for creating and retrieving one.

```proto
message User {
  int64 id = 1;
  string name = 2;
}

message CreateUserRequest {
  string name = 1;
}

message CreateUserResponse {
  User user = 1;
}

message GetUserRequest {
  int64 user_id = 1;
}

message GetUserResponse {
  User user = 1;
}
```

The generator exposes all five classes in the same Python module.

```python
users_pb2.User
users_pb2.CreateUserRequest
users_pb2.CreateUserResponse
users_pb2.GetUserRequest
users_pb2.GetUserResponse
```

### Import shared types across files

Give each domain its own files and import shared definitions where needed. For example, define `Money` in `company/common/v1/common.proto`.

```proto
syntax = "proto3";

package company.common.v1;

message Money {
  int64 units = 1;
  int32 nanos = 2;
  string currency_code = 3;
}
```

In `orders.proto`, import the file by path and refer to the type by its package-qualified name.

```proto
syntax = "proto3";

package company.orders.v1;

import "company/common/v1/common.proto";

message Order {
  int64 id = 1;
  company.common.v1.Money total = 2;
}
```

### Reuse Google's well-known types

Common imports cover timestamps, durations, empty messages, scalar wrappers, arbitrary embedded messages, and structured data.

```proto
import "google/protobuf/timestamp.proto";
import "google/protobuf/duration.proto";
import "google/protobuf/empty.proto";
import "google/protobuf/wrappers.proto";
import "google/protobuf/any.proto";
import "google/protobuf/struct.proto";
```

Import only the files you use. This example requires just `timestamp.proto`.

```proto
message User {
  google.protobuf.Timestamp created_at = 1;
}
```

## Practice

Return to the opening `company.users.v1.User` schema. Add an ordered list of roles and a creation timestamp. Keep the existing email field and its presence behavior. Which numbers can you assign?

**Check your result.** Import `google/protobuf/timestamp.proto` before the message. The following declarations use the next two free numbers and preserve fields `1` through `3`.

```proto
repeated string roles = 4;
google.protobuf.Timestamp created_at = 5;
```

After regeneration, a fresh user has an empty roles container and `HasField("email")` still returns `False`.

---

← [[02_Protobuf_Fundamentals|02 Fundamentals]] · [[00_Protobuf_Index|Course index]] · [[04_Protobuf_Python_Code_Generation|04 Python code generation]] →
