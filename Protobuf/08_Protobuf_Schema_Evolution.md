---
title: "08 Protobuf Compatibility and Schema Evolution"
aliases:
  - "Protobuf Schema Evolution"
  - "Protobuf Compatibility"
tags:
  - protobuf
  - compatibility
  - schema-evolution
---

# 08 Protobuf Compatibility and Schema Evolution

Services rarely upgrade together. During a migration, **old consumers must be able to read new messages, and new consumers must be able to read old messages**. Check both directions before deploying a schema change.

## Adding an optional field

Version 1 of `User` has two fields.

```proto
message User {
  int64 id = 1;
  string name = 2;
}
```

Version 2 adds `email` with a fresh field number.

```proto
message User {
  int64 id = 1;
  string name = 2;
  optional string email = 3;
}
```

| Producer → consumer | What the consumer sees |
| --- | --- |
| v2 → v1 | The old parser reads `id` and `name`. The wire type tells it how to skip field `3`. |
| v1 → v2 | The new parser reads `id` and `name` and sees that `email` is absent. |

This addition works as long as the new application accepts users without an email address.

### What happens to unknown fields?

An older runtime can preserve unknown fields when it parses and reserializes a binary message. If a v1 service forwards a v2 user this way, the next v2 consumer may recover `email`.

Converting through JSON, building a fresh object from known fields, calling `DiscardUnknownFields()` or using an intermediate transformation that drops unknown fields can lose that email. Test the whole forwarding path.

### When absence has a meaning

With implicit scalar presence, a missing number and an explicitly supplied `0` look the same to the reader. This matters for patch requests where omission means “leave unchanged.”

```proto
message UpdateUserRequest {
  int64 user_id = 1;
  optional string name = 2;
  optional string email = 3;
}
```

With `optional`, the handler can use `request.HasField("email")` to distinguish an omitted email from an explicit empty string. The API can define the latter as a request to clear the address.

## Field numbers, names and meaning

A binary field contains a field number, a wire type and an encoded value. That explains why a change can parse successfully and still break callers.

| Proposed change | Consequence |
| --- | --- |
| `string name = 2;` → `string display_name = 2;` | Binary readers still identify field `2`. Python attribute access, generated client libraries, ProtoJSON, TextFormat and other name-based consumers may break. |
| `string email = 3;` → `string email = 7;` | The wire format treats these as two different fields. Readers looking for `3` miss `7`. |
| `string email = 3;` → `Address address = 3;` | Both are length-delimited. A new reader may try to parse old email bytes as an address. |
| `int64 id = 1;` → `string id = 1;` | The wire type changes. Even changes that share a wire type can alter value interpretation and generated code. |
| `string role = 1;` → `repeated string role = 1;` | Generated callers now handle a collection. A singular reader of several string values keeps only the last one. |
| Keep `int64 value = 1;` but change its meaning from a price in kopecks to a duration in seconds | The bytes still parse. Every consumer that treats the value as a price now computes the wrong result. |

**Never reuse a field number.** After retiring `email`, reserve both its number and its name in the message. Other fields are omitted here.

```proto
message User {
  reserved 3;
  reserved "email";
}
```

To change a type, give the replacement a new number and keep the old field during migration. For example, if the old field is already called `legacy_id`, the two declarations can coexist.

```proto
int64 legacy_id = 1 [deprecated = true];
string id = 4;
```

If the original field is named `id`, keep that name for existing callers and choose a fresh name for the replacement.

## Evolving an enum

Adding a value such as `STATUS_BLOCKED` is usually safer than changing an existing number. Consumers need a fallback for numeric values they do not recognize.

```proto
enum Status {
  STATUS_UNSPECIFIED = 0;
  STATUS_ACTIVE = 1;
  STATUS_BLOCKED = 2;
}
```

Keep existing numbers stable. When a value is retired, reserve its number and name to prevent accidental reuse.

```proto
enum Status {
  reserved 2;
  reserved "STATUS_BLOCKED";

  STATUS_UNSPECIFIED = 0;
  STATUS_ACTIVE = 1;
}
```

## Coordinating a rollout

Maintain one shared schema repository and generate language packages from it. Hand-copying `user.proto` into `service-a`, `service-b` and `service-c` lets the contracts drift apart.

```text
company-protos/
└── company/
    ├── users/v1/
    ├── orders/v1/
    └── common/v1/
```

Use **expand, migrate, contract** to replace a field over several releases. The first two phases also describe the deployment order for a simple addition.

### 1. Expand the schema

Add the new field alongside the old one. Deprecation signals that callers should migrate while the old field still works.

```proto
string old_id = 1 [deprecated = true];
string canonical_id = 2;
```

Check the current schema with `buf lint` and compare it with the previous contract on the local `main` branch using `buf breaking`.

```bash
buf lint
buf breaking --against '.git#branch=main'
```

### 2. Migrate readers, writers and stored data

1. Generate and release an updated software development kit (SDK).
2. Update and deploy consumers that prefer `canonical_id` and fall back to `old_id` for older records.
3. Update producers. Write both fields while any old reader still needs `old_id`. Write only the new field once all readers can use it.
4. Migrate stored data and verify that no consumer depends on the old field, including when replaying historical events.

### 3. Contract the schema

Only after all uses have stopped, remove the old declaration and reserve both identifiers.

```proto
reserved 1;
reserved "old_id";
```

A strict generated-code compatibility check can still flag removal. Review the impact on published clients even after deployed services have migrated.

## When to introduce a new package version

If a compatible migration is impractical or the new contract describes a different concept, put the new API in a separate major version. The original schema declares its package as follows.

```proto
package company.users.v1;
```

The new schema declares its own package.

```proto
package company.users.v2;
```

This allows `company.users.v1.User` and `company.users.v2.User` to coexist while clients migrate.

## Practice

A v2 producer sends a user with an email through a v1 relay. Predict what the final v2 reader sees if the relay first forwards the parsed binary message intact and then, in a second run, constructs a new user from `id` and `name`.

**Check your result.** A runtime that preserves unknown fields retains the email in the first run. In the second run, the relay never copies field `3`, so the final reader reports `email` as absent.

---

← [[07_Protobuf_Message_Transport|07 Message transport]] · [[00_Protobuf_Index|Course index]] · [[09_Protobuf_Buf_Workflow|09 Buf workflow]] →
