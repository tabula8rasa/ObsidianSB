---
title: "S3 Multipart Upload"
aliases:
  - "Multipart Upload"
  - "S3: урок 9"
tags:
  - s3
  - rustfs
  - multipart
  - course
---

# S3 Multipart Upload

**Multipart upload** sends independent parts of a single object. If the second half of a 12 MiB file fails, you can retry just those 6 MiB and keep the first part.

Parallel uploads can improve network utilization at the cost of more requests, buffers and client state. To resume after a process restart, persist the bucket, key, upload ID, part numbers and returned entity tags (ETags), along with enough information to reproduce the source byte ranges.

## When the object becomes visible

| Operation | Result |
| --- | --- |
| `CreateMultipartUpload` | Starts a session for one bucket and key. Set object metadata here and retain the returned `UploadId`. |
| `UploadPart` | Sends a numbered part for the session. Keep its [[S3_ETag\|ETag]] with the part number. |
| `CompleteMultipartUpload` | Takes an ordered list of part numbers and ETags, assembles the bytes and publishes the object. |
| `AbortMultipartUpload` | Cancels an unfinished session and releases associated resources. |

Before completion, a normal GET cannot read the new parts. For a fresh key, HEAD should find no object. An existing object never becomes a partially updated file during the transfer.

Uploading the same number again within one session replaces that part. Save the latest response. Parts can arrive in any order. Number them consecutively from 1 and submit the completion list in ascending order.

## Size and storage constraints

AWS S3 permits up to 10,000 parts, typically 5 MiB to 5 GiB each. The last part can be smaller than 5 MiB. Larger parts reduce request counts but cost more to retransmit.

The RustFS compatibility matrix covers the four basic operations. Record your server version and observed results before relying on AWS boundary behavior in RustFS.

> [!important] Transfer and storage are separate
> Multipart governs transmission. It makes no placement, replication or [[RustFS_Erasure_Coding|erasure coding]] decisions. A successful multipart upload on one local disk still leaves the file vulnerable to disk loss.

## Publish a 12 MiB object on RustFS

Use a [[RustFS_Local_Deployment|local RustFS instance]], a [[S3_AWS_CLI_Setup|configured AWS CLI]], `fish` and a writable `s3-course-lesson1` bucket. Work in a fresh directory. Reserve the two test keys below and verify they are unused before beginning.

### Start one session

```fish
set -gx AWS_PROFILE rustfs-lab
set -gx AWS_DEFAULT_OUTPUT json
dd if=/dev/urandom of=source.bin bs=1M count=12 status=none
split -b 6M source.bin part-
set EP http://127.0.0.1:9000
set B s3-course-lesson1
set K lesson09/complete.bin
set U (aws --endpoint-url $EP s3api create-multipart-upload --bucket $B --key $K --query UploadId --output text)
```

Record `$U` before proceeding. Keep the same shell open for the remaining steps.

### Upload and record both responses

```fish
aws --endpoint-url $EP s3api upload-part --bucket $B --key $K --upload-id $U --part-number 1 --body part-aa > response1.json
aws --endpoint-url $EP s3api upload-part --bucket $B --key $K --upload-id $U --part-number 2 --body part-ab > response2.json
```

Open `response1.json` and `response2.json`. Create `parts.json` from this template, replacing the two placeholders with the exact returned ETags. Keep the escaped quotes inside the JSON strings. Do not calculate the ETags yourself.

```json
{"Parts":[{"PartNumber":1,"ETag":"\"ETAG_1\""},{"PartNumber":2,"ETag":"\"ETAG_2\""}]}
```

Check the new key before completion.

```fish
aws --endpoint-url $EP s3api head-object --bucket $B --key $K
```

An authorized caller with listing permission should observe a missing key. An access error alone cannot establish absence.

### Complete and compare

```fish
aws --endpoint-url $EP s3api complete-multipart-upload --bucket $B --key $K --upload-id $U --multipart-upload file://parts.json
aws --endpoint-url $EP s3api get-object --bucket $B --key $K downloaded.bin
cmp source.bin downloaded.bin
```

Confirm the completion response succeeded. `cmp` should produce no output and exit successfully. For an independent digest check see [[S3_Checksums|S3 checksums]].

## Cancel a different upload

> [!warning] Stop all senders before aborting
> Wait for in-flight requests to finish. Aborting discards the unfinished session. AWS charges for stored parts until completion or cleanup. Supported [[S3_Lifecycle|lifecycle rules]] can clean up abandoned uploads.

Keep the completed object. Start another session, send just part one and abort that **new** ID.

```fish
set K2 lesson09/aborted.bin
set U2 (aws --endpoint-url $EP s3api create-multipart-upload --bucket $B --key $K2 --query UploadId --output text)
aws --endpoint-url $EP s3api upload-part --bucket $B --key $K2 --upload-id $U2 --part-number 1 --body part-aa
aws --endpoint-url $EP s3api abort-multipart-upload --bucket $B --key $K2 --upload-id $U2
aws --endpoint-url $EP s3api list-multipart-uploads --bucket $B
aws --endpoint-url $EP s3api head-object --bucket $B --key $K
```

Verify that `$U2` is absent from the upload list and that the first completed object still has a size of 12 MiB.

## Exercises

1. Use a fresh key and send part 2 before part 1. Keep the manifest ordered. Explain why `cmp` still succeeds.
2. Sketch the state you would save to resume after a restart. How would you detect a changed local source?
3. Explain why an ordinary object listing cannot rule out abandoned uploads.

## Result checklist

- [ ] I can distinguish a key from an upload ID and retain each part’s ETag.
- [ ] I completed the first session and compared the files byte for byte.
- [ ] I aborted the second session and checked the list of active uploads.
- [ ] I can explain why transfer parts tell me nothing about disk redundancy.

The original course checked the documentation on 2026-10-20. Validate limits on the installed RustFS build.

## Sources

- [AWS — Multipart upload overview](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
- [AWS — Multipart upload limits](https://docs.aws.amazon.com/AmazonS3/latest/userguide/qfacts.html)
- [RustFS — S3 compatibility matrix](https://docs.rustfs.com/en/reference/s3-compatibility)
