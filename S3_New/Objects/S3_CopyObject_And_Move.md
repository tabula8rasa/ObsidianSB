---
title: "S3 CopyObject and Move"
aliases:
  - "S3: урок 5"
  - "S3: урок 7"
  - "Moving and Renaming S3 Objects"
tags:
  - s3
  - rustfs
  - object-storage
  - http
  - course
---

# S3 CopyObject and Move

**CopyObject** writes a destination object from an existing source. To move `lesson07/source.txt` to `lesson07/archive.txt` in a general purpose bucket, copy it, verify the result and only then remove the source.

## What the copy preserves

Within the same S3 service, the application can request a server-side copy without downloading and re-uploading the body. For an object above the single-copy limit of 5 GiB in Amazon S3, use multipart copy. Check the supported limits of your RustFS build.

- `MetadataDirective=COPY` carries over supported source metadata.
- `MetadataDirective=REPLACE` uses the supplied metadata. Include the fields you need to retain.
- [[S3_Object_Metadata_And_Tags|Tagging]], encryption and destination permissions have separate controls and bucket defaults.

After a copy to a different key, the destination can be read independently. A failed delete can leave both keys in place.

## Plan for an interrupted move

```text
Check source state → CopyObject → verify destination
                   → DeleteObject on source → record result in the application database
```

There is no transaction across these operations. If the copy fails, keep the source. If the response is lost, inspect the destination before retrying. If a writer has replaced the source, deleting the current key could discard someone else's update. Record the expected source identity and use version-specific or supported [[S3_Conditional_Requests|conditional operations]] where needed.

## Move a test object on RustFS

Use the [[S3_AWS_CLI_Setup|local fish wrapper]], the unversioned `s3-course-lesson1` bucket and unused keys under `lesson07/`. This exercise assumes a single writer. Upload and copy can replace existing data.

```fish
printf 'Lesson 07\n' > lesson07.txt
s3 s3api put-object --bucket s3-course-lesson1 \
  --key lesson07/source.txt --body lesson07.txt
s3 s3api copy-object --copy-source s3-course-lesson1/lesson07/source.txt \
  --bucket s3-course-lesson1 --key lesson07/archive.txt
s3 s3api head-object --bucket s3-course-lesson1 --key lesson07/archive.txt
s3 s3api get-object --bucket s3-course-lesson1 --key lesson07/archive.txt archive.txt
cmp lesson07.txt archive.txt
```

Stop here to simulate an interruption. Both keys should exist. HEAD checks the destination headers, while `cmp` verifies the downloaded bytes against the known source.

> [!warning] Delete only the verified test source
> Continue only if the copy succeeded, the bytes match and the source has not changed. A separate HEAD followed by DELETE is vulnerable to a concurrent write.

```fish
s3 s3api delete-object --bucket s3-course-lesson1 --key lesson07/source.txt
s3 s3api get-object --bucket s3-course-lesson1 --key lesson07/archive.txt after.txt
cmp lesson07.txt after.txt
```

The copy should still match. With [[S3_Versioning|versioning]] enabled, an ordinary delete can create a delete marker. [[S3_Object_Lock|Object Lock]] can prevent removal of a protected version.

## Exercises

1. Resume the interrupted move when the destination already exists. How would you distinguish your own successful copy from an unrelated object?
2. Replace the source between verification and deletion in an isolated test. Identify what the application must check before retrying.
3. Design an idempotent database update for a worker that crashes immediately after the delete. For cleanup of multiple disposable keys, see [[S3_Batch_Delete|batch deletion]].
