---
title: "09 Checking and Publishing Protobuf Schemas with Buf"
aliases:
  - "Protobuf Buf Workflow"
  - "Buf in Production"
tags:
  - protobuf
  - buf
  - ci
  - sdk
---

# 09 Checking and Publishing Protobuf Schemas with Buf

Use **Buf** to check a schema on its own, compare it with an earlier release and generate client code. For example, renaming `user_id` to `account_id` can satisfy naming conventions while breaking every Python caller that reads `user_id`.

`protoc` compiles Protobuf schemas. Buf organizes schemas into modules, manages dependencies and runs checks and generators. Teams can also store schemas in a registry and distribute generated software development kits (SDKs).

## 1. Define the module

Start with Buf and `protoc` installed. Run the commands from `project/`.

```text
project/
├── proto/
│   └── demo/
│       └── v1/
│           └── user.proto
├── generated/
├── src/
├── buf.yaml
└── buf.gen.yaml
```

In `buf.yaml`, limit the module to `proto/`. This keeps unrelated files in `.venv/`, `node_modules/`, `build/` and `dist/` outside the module. The same file selects the lint and compatibility rules.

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

### If Buf finds schemas in the virtual environment

A diagnostic mentioning a path like this suggests that the module includes the entire project root.

```text
.venv/.../grpc_tools/_proto/google/protobuf/descriptor.proto
```

Prefer a dedicated `proto/` directory. If the module must start at the project root, explicitly exclude unrelated directories in `buf.yaml`.

```yaml
version: v2

modules:
  - path: .
    excludes:
      - .venv
      - build
      - dist
```

## 2. Check the current schema

`buf lint` checks naming conventions, packages, directory layout, enums, remote procedure call (RPC) request and response types, imports and style. It cannot validate individual message values or business rules.

For example, this declaration uses the wrong case for both the message and its field.

```proto
message user {
  int64 UserId = 1;
}
```

Use the following complete schema in `proto/demo/v1/user.proto`. The path relative to the module root matches the package.

```proto
syntax = "proto3";

package demo.v1;

message User {
  int64 user_id = 1;
}
```

```bash
buf lint
```

For a company API, the same message could live in `proto/company/users/v1/users.proto` with `package company.users.v1;`.

## 3. Compare against a baseline

In a Git repository where the local `main` branch contains the previous schema, run the following check.

```bash
buf breaking \
  --against '.git#branch=main'
```

`buf breaking` compares two versions. Depending on the rules, it can flag changed field types or numbers, deleted APIs, moved types and renames that break source code or ProtoJSON.

| Rule category | Compatibility it checks |
| --- | --- |
| `FILE` | Generated source code, including which `.proto` file declares a type |
| `PACKAGE` | Generated code at package level, allowing more moves between files in the same package |
| `WIRE_JSON` | Binary encoding and ProtoJSON |
| `WIRE` | Binary encoding alone, the least restrictive option |

Start with `FILE` for this project and for services that distribute generated clients. A field rename illustrates the difference. The binary field number can stay the same while the generated Python attribute changes.

## 4. Generate Python code

Create `buf.gen.yaml` beside `buf.yaml`. The built-in Python generator uses the local `protoc` executable.

```yaml
version: v2

plugins:
  - protoc_builtin: python
    out: generated
```

```bash
buf generate
```

For the demo schema, look for `generated/demo/v1/user_pb2.py`. The output follows the path under `proto/` and the source filename.

For the company schema, set `out: generated/python`. If you also configure a gRPC Python plugin for a schema with a service, the output can include both modules.

```text
generated/python/
└── company/
    └── users/
        └── v1/
            ├── users_pb2.py
            └── users_pb2_grpc.py
```

## 5. Package generated code as an SDK

Code generation turns `users.proto` into `users_pb2.py`. An SDK adds packaging metadata and a version so consumers can install a release. This example also includes type stubs from a `pyi` generator and the gRPC module.

```text
company-users-protobuf-python/
├── pyproject.toml
└── company/users/v1/
    ├── users_pb2.py
    ├── users_pb2.pyi
    └── users_pb2_grpc.py
```

If the team publishes the distribution as `company-users-protobuf`, consumers can pin a release from the team's package index.

```bash
pip install company-users-protobuf==1.5.0
```

The same schemas can supply a Python package, a Java archive (JAR), a Go module and an npm package. The publishing team maintains the compiler, plugins, generator versions and build pipeline centrally. Consumers install a dependency without copying schemas or setting up their own generators.

Services can temporarily use `company-users-protobuf==1.4.0` and `company-users-protobuf==1.5.0` side by side as long as the contracts remain compatible.

## 6. Automate review and publication

1. Open a pull request with the `.proto` changes.
2. Run `buf lint` and `buf breaking` in continuous integration (CI).
3. Ask the API owner to review the change, including any changes in field meaning.
4. After approval and merge, run `buf generate`, build the SDK and publish a versioned release.
5. Update the consuming services in a compatible rollout order.

Use `CODEOWNERS` to route each change to the team responsible for that part of the contract.

```text
/proto/company/users/  @users-team
/proto/company/orders/ @orders-team
/proto/company/common/ @architecture-team
```

To require approval before merging, enable the corresponding code owner review rule in the repository.

## Practice

Run `buf lint` and `buf generate` on the demo schema. With the original schema on `main`, rename `user_id` to `account_id` on a working branch, keep field number `1`, and run `buf lint` and `buf breaking --against '.git#branch=main'`.

**Check your result.** The original schema generates `generated/demo/v1/user_pb2.py`. Both field names pass lint. The `FILE` comparison flags the rename because generated callers still expect `user_id`.

---

← [[08_Protobuf_Schema_Evolution|08 Schema evolution]] · [[00_Protobuf_Index|Course index]] · [[10_Protobuf_Python_Project|10 Python project]] →
