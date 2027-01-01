---
title: "Protobuf Course Index"
aliases:
  - "Protocol Buffers Hub"
  - "Protobuf Course"
tags:
  - protobuf
  - python
  - serialization
---

# Protobuf Course Index

**Protocol Buffers (Protobuf)** defines how to describe structured data in a schema and encode it as compact binary messages. Follow a `User` record from its first field declaration to a working Python client and server.

## Schemas and messages

- [[01_Protobuf_Overview|01 Protobuf overview]] — Generate a Python class and read Alex’s record back from bytes.
- [[02_Protobuf_Fundamentals|02 Protobuf fundamentals]] — Trace a message between services that use different languages.
- [[03_Protobuf_Messages_And_Fields|03 Messages and fields]] — Choose field numbers, types, presence rules and collections.

## Python and the wire format

- [[04_Protobuf_Python_Code_Generation|04 Python code generation]] — Inspect the descriptors and classes in `user_pb2.py`.
- [[05_Protobuf_In_Python|05 Working with messages in Python]] — Copy, merge and clear values, then inspect which fields are set.
- [[06_Protobuf_Wire_Format|06 Wire format]] — Decode the bytes for `id = 150` by hand.

## Transport and schema changes

- [[07_Protobuf_Message_Transport|07 Message transport]] — Compare message boundaries in TCP, HTTP, Kafka and gRPC.
- [[08_Protobuf_Schema_Evolution|08 Compatibility and schema evolution]] — Plan a rollout while old and new readers coexist.
- [[09_Protobuf_Buf_Workflow|09 Working with Buf]] — Check the contract, generate code and publish a versioned package.

## Project and troubleshooting

- [[10_Protobuf_Python_Project|10 Python project]] — Save Ann’s record, send it over TCP and add an optional field.
- [[11_Protobuf_Troubleshooting|11 Troubleshooting]] — Diagnose imports, decoding errors and schema mismatches using the project’s `user.bin`.
