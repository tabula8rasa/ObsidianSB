---
title: "S3 Object Metadata and Tags"
aliases:
  - "Object Tagging"
  - "S3 User Metadata"
tags:
  - s3
  - rustfs
  - object-storage
  - course
---

# S3 Object Metadata and Tags

A document can carry `stage=draft` as user metadata and `stage=reviewed` as a tag at the same time. They are separate attributes with different read and update operations.

## Choose the right attribute

| Group | Examples | How to change it | How to read it |
| --- | --- | --- | --- |
| System metadata | `Content-Type`, `Content-Length`, `Last-Modified`, `ETag` | Set writable headers during upload. The service derives values such as length. | `HeadObject` |
| User metadata | `x-amz-meta-source` and `x-amz-meta-stage` | Write a new object or copy with `MetadataDirective=REPLACE` | `HeadObject` |
| Object tags | Key/value pairs, up to ten per object in Amazon S3 | `PutObjectTagging` or `DeleteObjectTagging` without resending the body | `GetObjectTagging` |

The declared media type tells a client how to interpret the bytes. The [[S3_ETag|ETag]] identifies a representation for supported comparisons. HEAD does not return the complete tag set, and [[S3_Object_Keys_And_Listing|ListObjectsV2]] cannot search user metadata.

## Compare two values of the same name

Use a writable RustFS bucket named `s3-course-lesson1`, permission to manage tags and the [[S3_AWS_CLI_Setup|local fish wrapper]]. Use a fresh `lesson06/document.txt` key. These operations replace the object and its tag set.

```fish
printf 'Metadata lesson 06\n' > lesson06.txt
s3 s3api put-object --bucket s3-course-lesson1 \
  --key lesson06/document.txt --body lesson06.txt \
  --content-type text/plain --metadata source=course,stage=draft
s3 s3api head-object --bucket s3-course-lesson1 \
  --key lesson06/document.txt
s3 s3api put-object-tagging --bucket s3-course-lesson1 \
  --key lesson06/document.txt \
  --tagging '{"TagSet":[{"Key":"stage","Value":"reviewed"}]}'
s3 s3api get-object-tagging --bucket s3-course-lesson1 \
  --key lesson06/document.txt
```

Repeat HEAD. Its `Metadata` should still contain `stage=draft`, while `GetObjectTagging` returns `reviewed`. Updating a tag did not require uploading the document a second time.

## Replace metadata through a server-side copy

The following [[S3_CopyObject_And_Move|copy]] writes back to the same test key. Include all user metadata and writable headers that you want to retain. A versioned bucket can acquire another version.

```fish
s3 s3api copy-object \
  --copy-source s3-course-lesson1/lesson06/document.txt \
  --bucket s3-course-lesson1 --key lesson06/document.txt \
  --metadata-directive REPLACE --content-type text/plain \
  --metadata source=course,stage=reviewed
```

```fish
s3 s3api head-object --bucket s3-course-lesson1 --key lesson06/document.txt
s3 s3api get-object-tagging --bucket s3-course-lesson1 --key lesson06/document.txt
s3 s3api get-object --bucket s3-course-lesson1 --key lesson06/document.txt checked06.txt
cmp lesson06.txt checked06.txt
```

Expect `source=course` and `stage=reviewed` in metadata. Inspect tags separately because their copy behavior depends on the tagging options. The downloaded bytes should still match.

## Exercises

1. Change only the tag to `approved` and verify that the user metadata still reads `reviewed`.
2. Change `source` while keeping `stage` and the original bytes. Verify both the headers and the download.
3. Decide where to store `owner_id`, `original_filename`, `content_type` and `storage_key` in an application using PostgreSQL and S3. Which fields need indexed searches?
