---
title: "S3 Object Operations"
aliases:
  - "S3: урок 4"
  - "PutObject, GetObject, HeadObject and DeleteObject"
tags:
  - s3
  - rustfs
  - object-storage
  - course
---

# S3 Object Operations

An S3 object consists of a **body** of bytes and **metadata**. To check the size of `docs/lesson04.txt` without transferring its contents, request its headers with `HeadObject`.

## What crosses the network?

| Operation | Method | Request or response |
| --- | --- | --- |
| `PutObject` | PUT | Upload a body and attributes under a key |
| `HeadObject` | HEAD | Read object headers without the body |
| `GetObject` | GET | Download the bytes and associated headers |
| `DeleteObject` | DELETE | Remove the key or create a delete marker in a versioned bucket |

The same key can point to new content after a second PUT. If the application must preserve the first body, consider [[S3_Versioning|versioning]]. To prevent one writer from silently overwriting another, consider [[S3_Concurrent_Writes|conditional writes]].

## Write and read one object

Use the [[S3_AWS_CLI_Setup|fish wrapper]] and an unversioned RustFS test bucket named `s3-course-lesson1`. Reserve `docs/lesson04.txt` for this experiment. A PUT can replace an existing object at that key.

```fish
printf 'Object storage lesson 04\n' > lesson04.txt
s3 s3api put-object --bucket s3-course-lesson1 \
  --key docs/lesson04.txt --body lesson04.txt --content-type text/plain
s3 s3api head-object --bucket s3-course-lesson1 --key docs/lesson04.txt
s3 s3api get-object --bucket s3-course-lesson1 \
  --key docs/lesson04.txt downloaded04.txt
cmp lesson04.txt downloaded04.txt
```

Check `ContentLength` against `wc -c < lesson04.txt` and verify that `ContentType` is `text/plain`. HEAD writes no file. GET writes `downloaded04.txt` and `cmp` stays silent when the bytes match.

## Delete only the test object

The following operation removes the current test key. Leave the local copies available for comparison.

```fish
s3 s3api delete-object --bucket s3-course-lesson1 --key docs/lesson04.txt
s3 s3api head-object --bucket s3-course-lesson1 --key docs/lesson04.txt
```

The ordinary HEAD should no longer succeed. With permission to list the bucket, expect a missing-object response. The previous local download remains readable. This API result does not establish that every historical version or physical copy has disappeared.

A successful PUT confirms the write. If another application needs to react to it, use [[S3_Event_Notifications|event notifications]] and check delivery separately.

## Exercises

1. Repeat the PUT with a longer string and compare `ContentLength` before and after.
2. Record the HEAD result before uploading, after uploading and after deleting. Which states can be distinguished with your permissions?
3. Sketch a pair of overlapping PUT requests. Decide when a client should reject a stale update and when the application should retain both versions.
