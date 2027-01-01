---
title: "09. gRPC Context and Errors"
aliases:
  - "gRPC Status Codes"
  - "gRPC Deadlines and Cancellation"
tags:
  - grpc
  - python
  - asyncio
---

# 09. gRPC Context and Errors

Use the server's **call context** to report a missing user, then inspect the status on the client. Each remote procedure call (RPC) has its own `ServicerContext`, even when several calls use the same handler.

## Report a missing user

The [[03_gRPC_Python_Server|Python server]] passes the request and its context to the handler.

```python
async def GetUser(
    self,
    request,
    context: grpc.aio.ServicerContext,
):
    ...
```

If the lookup fails, end this call with a status code and a message.

```python
await context.abort(
    grpc.StatusCode.NOT_FOUND,
    f"user {request.user_id} not found",
)
```

`abort()` raises an exception to stop normal handler execution. A trailing `return` in the following pattern is unreachable.

```python
await context.abort(...)
return
```

On the [[04_gRPC_Python_Client|Python client]], catch the RPC error and inspect both fields.

```python
try:
    response = await stub.GetUser(request)

except grpc.aio.AioRpcError as error:
    print(error.code())
    print(error.details())
```

If user `999` is missing, the client prints these lines.

```text
StatusCode.NOT_FOUND
user 999 not found
```

## Interpret the status

| Status | Meaning |
| --- | --- |
| `OK` | The call succeeded. |
| `CANCELLED` | The call was cancelled. |
| `UNKNOWN` | The error could not be classified. |
| `INVALID_ARGUMENT` | An argument is invalid regardless of the current system state. |
| `DEADLINE_EXCEEDED` | The caller ran out of time before receiving the result. |
| `NOT_FOUND` | The requested resource is missing. |
| `ALREADY_EXISTS` | The resource being created already exists. |
| `PERMISSION_DENIED` | The identified caller lacks permission. |
| `UNAUTHENTICATED` | The request lacks valid credentials. |
| `RESOURCE_EXHAUSTED` | A quota or another resource has run out. |
| `FAILED_PRECONDITION` | The system must be in a different state for the operation to succeed. |
| `ABORTED` | The operation stopped, often because of a concurrency conflict. |
| `OUT_OF_RANGE` | The operation exceeds the current valid range. |
| `UNIMPLEMENTED` | The service does not support the operation. |
| `INTERNAL` | An internal error occurred. |
| `UNAVAILABLE` | The service is unavailable, often temporarily. |
| `DATA_LOSS` | Data was lost or corrupted beyond recovery. |

## Set a deadline and handle cancellation

If A waits for B, B waits for C, and C waits for D, a delay in D can hold up all three callers. A **deadline** limits how long a caller will wait. This client sets a three-second timeout.

```python
response = await stub.GetUser(
    request,
    timeout=3,
)
```

If the deadline expires first, the client sees `DEADLINE_EXCEEDED`. A deadline, explicit cancellation, channel closure, network failure, or application decision can interrupt a call. For long-lived streams, [[10_gRPC_Queues_And_Shared_State|remove the subscriber]] when the handler exits.

**Metadata** carries key-value pairs alongside the Protobuf payload. Typical examples include authorization credentials, trace and request IDs, a tenant identifier, and a locale.

## Decide whether to retry

A failed call can leave the outcome of a write unknown.

```text
Server commits the change → response is lost → client cannot tell whether the write succeeded
```

Design writes to be **idempotent** before retrying them so that repeating a request has the same effect as applying it once. gRPC alone cannot make a distributed operation atomic or provide the other transaction guarantees of consistency, isolation, and durability (ACID).

## Practice

Request a missing user with ID `999`. Then add `await asyncio.sleep(4)` before the lookup in the test handler and repeat the request with `timeout=3` inside the client's `try` block. Check that the first call reports `NOT_FOUND` and the second reports `DEADLINE_EXCEEDED` before the lookup finishes.

---

[[08_gRPC_Stream_And_Connection_Shutdown|← Previous (08)]] · [[00_gRPC_Index|Course index]] · [[10_gRPC_Queues_And_Shared_State|Next (10) →]]
