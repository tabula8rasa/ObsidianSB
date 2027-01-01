---
title: "06 Protobuf Wire Format and Serialization"
aliases:
  - "Decoding Protobuf Bytes"
tags:
  - protobuf
  - wire-format
  - serialization
---

# 06 Protobuf Wire Format and Serialization

Decode a 13-byte `User` message by hand. The **wire format** identifies fields by number and tells the reader how to consume each value. A compatible schema supplies the names and precise types.

## 1. Locate the fields

This minimal schema shows the three fields used here. The `User` class from lesson 04 produces the same encoding for these values, including the selected `email` member of `contact`.

```proto
message User {
  int64 id = 1;
  string name = 2;
  string email = 3;
}
```

```python
from user_pb2 import User

user = User(id=150, name="Ann", email="a@b")
payload = user.SerializeToString()
print(payload.hex(" "))
```

One possible output is

```text
08 96 01 12 03 41 6e 6e 1a 03 61 40 62
```

| Field | Key | Length | Value bytes | Decoded value |
| --- | --- | --- | --- | --- |
| `1` (`id`) | `08` | — | `96 01` | `150` |
| `2` (`name`) | `12` | `03` | `41 6e 6e` | `"Ann"` |
| `3` (`email`) | `1a` | `03` | `61 40 62` | `"a@b"` |

The payload carries no labels such as `User`, `id`, `name`, `email`, `int64` or `string`. For example, `03` counts bytes. The schema tells the decoder to read those bytes as UTF-8 text.

## 2. Read the key

Each record starts with a key encoded as a variable-length integer (varint). Its low three bits hold the wire type. The remaining bits hold the field number.

```text
key = (field_number << 3) | wire_type
field_number = key >> 3
wire_type = key & 7
```

| Wire type | How to consume the value | Schema types |
| --- | --- | --- |
| `0` | Read a varint. | `int32`, `int64`, unsigned and ZigZag variants, `bool`, enums |
| `1` | Read eight bytes. | `fixed64`, `sfixed64`, `double` |
| `2` | Read a varint length, then that many bytes. | `string`, `bytes`, messages, packed repeated values |
| `5` | Read four bytes. | `fixed32`, `sfixed32`, `float` |

Types `3` and `4` mark the start and end of legacy groups. Even when a reader does not recognize a field number, the wire type tells it how to skip the record. This is why older readers can usually handle newly added fields.

## 3. Decode the integer

For `int64 id = 1;` the wire type is `0`. The key is `(1 << 3) | 0 = 8`, written as `08` in hexadecimal.

A varint stores seven data bits per byte, starting with the least significant group. The high bit is set when another byte follows.

1. `96` has its high bit set. Removing it leaves `0x16`, or `22`.
2. `01` has its high bit clear, so the value ends here. This group's contribution is `1 × 128`.
3. Add the two contributions to get `22 + 128 = 150`. The entire field takes three bytes, `08 96 01`.

```text
1   → 01
127 → 7f
128 → 80 01
150 → 96 01
```

Small positive integers take little space. Negative `int32` and `int64` values take ten bytes each for the value alone. When designing a field for small signed values, consider `sint32` or `sint64`. These types apply **ZigZag** before varint encoding.

```text
 0 → 0
-1 → 1
 1 → 2
-2 → 3
 2 → 4
```

## 4. Decode length-delimited values

For `string name = 2;` the key is `(2 << 3) | 2 = 18`, or `12` in hexadecimal. The next byte, `03`, gives the length of `"Ann"` in UTF-8.

```text
key | length | contents
12  | 03     | 41 6e 6e
```

A nested message uses the same layout. Consider a separate schema where field `3` holds an address.

```proto
message Address {
  string city = 1;
}

message User {
  Address address = 3;
}
```

The encoder serializes `Address` first, computes the byte count, then writes the outer key, length and inner payload. With `city = "Ann"`, the five inner bytes include the city's own key and length.

```text
1a | 05 | 0a 03 41 6e 6e
```

### Repeated numbers

For `repeated int32 scores = 1;` with values `1`, `2` and `3`, compare these two valid encodings.

```text
Unpacked   08 01 | 08 02 | 08 03
Packed     0a 03 | 01 02 03
```

Unpacked records repeat the key for every element. Packed records use one length-delimited key and a total byte count for the encoded elements. Proto3 packs eligible repeated scalar fields by default.

## 5. Account for omitted values and field order

```python
user = User(id=0, name="")
payload = user.SerializeToString()
assert payload == b""
```

Both fields use implicit presence. Their default values take no space, so the reader cannot distinguish an omitted field from an explicitly supplied default. Use `optional` when that distinction matters.

For the original three distinct fields, both `1, 2, 3` and `3, 1, 2` are valid orders. Treat the decoded fields as the contract. To make serialization more repeatable within one implementation, you can request deterministic output.

```python
message = User(id=150, name="Ann", email="a@b")
payload = message.SerializeToString(deterministic=True)
```

The resulting bytes can still change across languages, runtimes, versions or schema revisions. If a long-lived signature scheme depends on identical bytes, define a canonical representation explicitly.

## 6. Specify the message type and boundaries

The receiver needs to know whether to decode `demo.v1.User`, `company.users.v1.User` or another type. A Hypertext Transfer Protocol (HTTP) endpoint, a gRPC method, a Kafka topic or a dedicated channel can establish the type. A shared channel can use an envelope with an explicit type field.

Length-delimited **fields** carry their own size. A complete Protobuf **message** has no built-in end marker. Concatenating two messages leaves the receiver without a boundary.

```text
Without framing   message1 bytes | message2 bytes
With framing      length1 | message1 bytes | length2 | message2 bytes
```

A stream protocol can prefix each payload with its size. An HTTP body, a Kafka record, a gRPC frame or a separate file can also provide the boundary when each holds one message.

## Practice

Save the populated message from section 5. Predict the key and length of `email`, then compare the compiler's output with and without the schema. Run the commands beside `user.proto` with standalone `protoc` installed.

```python
from pathlib import Path

Path("user.bin").write_bytes(payload)
print(payload.hex(" "))
```

```bash
protoc --decode_raw < user.bin
protoc --decode=demo.v1.User user.proto < user.bin
```

Look for field `3` in the raw output and `email: "a@b"` in the schema-aware output. Its key is `(3 << 3) | 2 = 26`, or `1a` in hexadecimal. The next byte is `03` because `a@b` occupies three bytes.

---

← [[05_Protobuf_In_Python|05 Working with messages]] · [[00_Protobuf_Index|Course index]] · [[07_Protobuf_Message_Transport|07 Message transport]] →
