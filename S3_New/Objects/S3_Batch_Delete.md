---
title: "S3 Batch Delete"
aliases:
  - "DeleteObjects"
  - "S3 Multi-Object Delete"
tags:
  - s3
  - rustfs
  - object-storage
  - course
---

# S3 Batch Delete

**DeleteObjects** submits a list of keys or versions in one request. A successful HTTP response can contain individual failures, so inspect `Errors` before marking a cleanup job complete.

## Prepare a disposable batch

Amazon S3 accepts up to 1,000 entries per request. Split larger lists into batches and keep a record of which entries belong to each request. When deleting a particular [[S3_Versioning|version]], include its `VersionId` alongside `Key`. Omitting it in a versioning-enabled bucket normally creates a delete marker.

Use a writable, unversioned RustFS test bucket named `s3-course-lesson1` and the [[S3_AWS_CLI_Setup|local fish wrapper]]. Reserve the two keys for this experiment. If `archive.txt` already exists from a [[S3_CopyObject_And_Move|copy exercise]], use a fresh prefix throughout or confirm it is disposable before replacing it.

```fish
printf 'Lesson 07\n' > lesson07.txt
for key in lesson07/archive.txt lesson07/temporary.txt
    s3 s3api put-object --bucket s3-course-lesson1 --key $key --body lesson07.txt
end
s3 s3api list-objects-v2 --bucket s3-course-lesson1 --prefix lesson07/
```

## Delete and inspect the result

> [!warning] This removes both named objects
> Check the endpoint, bucket and exact keys. The request has no automatic rollback if only one deletion succeeds.

```fish
s3 s3api delete-objects --bucket s3-course-lesson1 \
  --delete '{"Objects":[{"Key":"lesson07/archive.txt"},{"Key":"lesson07/temporary.txt"}],"Quiet":false}'
```

With `Quiet=false`, inspect the returned `Deleted` entries as well as any `Errors`. A missing key can be reported as successfully deleted. A successful entry alone does not prove that an object existed before the request.

```fish
s3 s3api list-objects-v2 --bucket s3-course-lesson1 --prefix lesson07/
```

The two test keys should be absent. Other keys under the prefix should remain unchanged. This observation says nothing about immediate physical erasure or retained versions.

## Handle a partial failure

Imagine an account allowed to delete `archive.txt` but denied access to `temporary.txt`. A mixed response could look like this simplified example.

```json
{
  "Deleted": [{"Key": "lesson07/archive.txt"}],
  "Errors": [{"Key": "lesson07/temporary.txt", "Code": "AccessDenied"}]
}
```

Record the successful entry. Check [[S3_Access_Control|permissions]] and possible [[S3_Object_Lock|retention restrictions]] on the failed entry. Retry only eligible failures after addressing the cause. If no response arrives, reconcile current state before resubmitting a batch.

**Exercise.** Use a restricted test account to compare a request-level failure with a response containing per-key errors. Which entries can a cleanup worker mark complete in each case?
