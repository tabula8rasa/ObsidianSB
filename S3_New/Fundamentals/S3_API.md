---
title: "S3 API"
aliases:
  - "S3: урок 2"
  - "S3 HTTP Requests"
tags:
  - s3
  - rustfs
  - http
  - aws-cli
  - course
---

# S3 API

The **S3 application programming interface (API)** maps operations to HTTP requests. To distinguish a listing from a download, look at the method, path, query parameters and headers together.

The [[S3_Object_Storage|object storage model]] explains what the bucket and key identify. For a hands-on comparison of PUT, GET, HEAD and DELETE, see [[S3_Object_Operations|object operations]].

## Read the request

Suppose the local RustFS bucket `reports` contains `docs/a.txt`. These simplified requests omit authentication headers.

```http
GET /reports?list-type=2&prefix=docs%2F HTTP/1.1
Host: 127.0.0.1:9000
```

The service decodes `docs%2F` as `docs/`. The result lists matching keys and summary attributes. The bytes of `a.txt` stay on the server.

```http
GET /reports/docs/a.txt HTTP/1.1
Host: 127.0.0.1:9000
Range: bytes=0-3
```

Here the path selects one object. The header requests its first four bytes. A successful [[S3_Range_Requests|partial read]] returns `206 Partial Content`. Without the header a normal successful download returns the full body. A `HEAD` on that path requests headers alone.

## Follow a signed request

```text
AWS CLI → HTTP method, URL, headers and Signature Version 4
        → RustFS verifies the signature and checks permission
        → HTTP status, headers and operation-specific response body
        → CLI parses the result and displays JSON or text
```

[[S3_Signature_V4|Signature Version 4]] binds request details to credentials, a date and a region. The secret key stays with the signer. A valid signature can identify a caller whose [[S3_Access_Control|policy]] still denies access.

Many S3 control operations return XML. The JSON printed by the AWS command line interface (CLI) represents parsed fields. A download instead writes the object's bytes to the file selected by the caller.

## Compare clients on RustFS

Use the [[S3_AWS_CLI_Setup|local fish wrapper]] with permission to list buckets.

```fish
s3 s3api list-buckets
s3 s3api list-buckets --query 'Buckets[].Name' --output text
s3 s3 ls
curl -i http://127.0.0.1:9000/
```

The first two commands call `ListBuckets`. The second selects names locally after receiving the response. In contrast, `--prefix` on `list-objects-v2` sends a filter to the server. High-level `aws s3` commands such as `cp` and `sync` can make several requests. The final `curl` request is unsigned. Record its status and response body separately.

## Check the exchange

Run `s3 --debug s3api list-buckets` locally and locate the method, [[S3_Endpoints_And_Addressing|endpoint]] and status. Keep the diagnostic log private. Explain which part of the request changes when you ask for a different prefix and which part changes when you only change `--output`.
