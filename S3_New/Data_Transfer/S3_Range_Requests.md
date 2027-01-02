---
title: "S3 Range Requests"
aliases:
  - "Partial Object Reads"
  - "S3: урок 5"
  - "S3: урок 8"
tags:
  - s3
  - rustfs
  - http
  - object-storage
  - course
---

# S3 Range Requests

A **range request** is a `GetObject` call that asks for only part of an object. For a file beginning with `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`, the range `bytes=10-15` returns `ABCDEF`.

## Interpret offsets and response headers

Offsets start at zero. Both endpoints are inclusive.

| Range | Bytes selected |
| --- | --- |
| `bytes=10-15` | Six bytes, from offset 10 through 15 |
| `bytes=10-` | From offset 10 through the last byte |
| `bytes=-5` | The last five bytes |

A successful partial response is `206 Partial Content`. `Content-Range` identifies the returned offsets and the total size. `Content-Length` counts only the returned bytes. An unsatisfiable range produces `416 Range Not Satisfiable`. AWS S3 supports one range per GET.

Reading a range leaves the object unchanged. To write one object in parts, use [[S3_Multipart_Upload|multipart upload]].

## Read six bytes on RustFS

Use a [[RustFS_Local_Deployment|local RustFS instance]], a writable lab bucket `s3-course-lesson1` and the [[S3_AWS_CLI_Setup|s3 wrapper for fish]]. The commands replace the test key `lesson08/data.txt`. Run them in an empty directory.

```fish
printf '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ\n' > lesson08.txt
s3 s3api put-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --body lesson08.txt
s3 s3api get-object --bucket s3-course-lesson1 \
  --key lesson08/data.txt --range bytes=10-15 part08.txt
printf ABCDEF > expected08.txt
cmp part08.txt expected08.txt
```

Expect `cmp` to exit silently. The newline written by `printf` makes this object 37 bytes long. Expect a range of `bytes 10-15/37` and a returned length of `6`.

## Reassemble a changing object safely

A concurrent overwrite between two GETs can produce a mixture of revisions. Read the size and [[S3_ETag|ETag]] with HEAD first. Split the size into nonoverlapping ranges. Add `If-Match` with the same ETag to every GET. Assemble successful results in offset order only after all requests succeed.

On a failed condition, discard the partial result and refresh the metadata. With [[S3_Versioning|versioning]] enabled, you can instead address the same version ID on every request. See [[S3_Conditional_Requests|conditional requests]] for a reproducible stale-tag test.

## Exercises

1. Request `bytes=-5`. Compare against `printf 'WXYZ\n'` saved to a file. The trailing newline occupies the last byte.
2. Request `bytes=37-` and inspect the error. Why is 37 already outside the object?
3. Fetch `bytes=0-15` and `bytes=16-` separately. Write a new value between reads and verify the second conditional request prevents you from assembling mixed revisions.
