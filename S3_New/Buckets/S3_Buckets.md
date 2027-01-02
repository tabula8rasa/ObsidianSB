---
title: "S3 Buckets"
aliases:
  - "S3: урок 3"
  - "S3 Bucket Operations"
tags:
  - s3
  - rustfs
  - bucket
  - aws-cli
  - course
---

# S3 Buckets

A **bucket** gives objects a shared key space and a place to configure storage and access settings. Two buckets can each hold `docs/report.pdf` without a name collision.

## Names and isolation

In the shared namespace for general purpose Amazon S3 buckets, a name must be unique within the AWS partition. A local RustFS installation has its own namespace. A client needs the [[S3_Endpoints_And_Addressing|endpoint]] to identify which service holds `s3://reports/docs/report.pdf`.

For general purpose Amazon S3 buckets, use 3–63 lowercase letters, digits, periods or hyphens. Start and end with a letter or digit. Avoid adjacent periods, IP address forms and reserved names or affixes. Check implementation-specific restrictions before relying on a name accepted locally.

A new bucket gives you a configuration boundary. It does not provision a separate disk, data copy, user or access policy. An application can put all users in `user-files` under `users/{id}/{file_id}` or manage separate buckets. In either design, [[S3_Access_Control|permissions]] must enforce isolation.

## Bucket operations

| Operation | Path-style HTTP request | Result |
| --- | --- | --- |
| `CreateBucket` | `PUT /reports` | Creates a bucket |
| `ListBuckets` | `GET /` | Lists buckets visible through this operation |
| `HeadBucket` | `HEAD /reports` | Checks access without returning a body |
| `DeleteBucket` | `DELETE /reports` | Removes an empty bucket |

A successful `HeadBucket` returns HTTP `200`. A failed check alone may not distinguish a missing bucket from insufficient permission. Record the status and check the identity and endpoint as well.

## Try an empty and a nonempty bucket

Use the [[S3_AWS_CLI_Setup|local fish function]] with bucket administration rights. The local example signs for `us-east-1` and omits `LocationConstraint`. Creating buckets in other AWS regions can require explicit location configuration.

```fish
s3 s3api create-bucket --bucket s3-course-lesson03
s3 s3api list-buckets --query 'Buckets[].Name'
s3 s3api head-bucket --bucket s3-course-lesson03
echo $status
```

For the deletion test, use a fresh, unversioned bucket. Stop if the name is already in use. Keep the first bucket and the shared lab bucket intact.

```fish
s3 s3api create-bucket --bucket s3-course-lesson03-disposable
printf 'test\n' > temporary.txt
s3 s3api put-object --bucket s3-course-lesson03-disposable \
  --key marker.txt --body temporary.txt
```

> [!warning] These commands remove test data
> Confirm the disposable bucket contains only `marker.txt`. The first deletion should fail with `BucketNotEmpty`. If it fails for a different reason, investigate before continuing.

```fish
s3 s3api delete-bucket --bucket s3-course-lesson03-disposable
```

Remove the object, retry and check the list.

```fish
s3 s3api delete-object --bucket s3-course-lesson03-disposable --key marker.txt
s3 s3api delete-bucket --bucket s3-course-lesson03-disposable
s3 s3api list-buckets --query 'Buckets[].Name'
```

Only the disposable bucket should disappear. With [[S3_Versioning|versioning]], an ordinary object delete can leave versions and delete markers. Those entries must also be removed before the bucket is empty.

## Exercises

1. Create and remove an empty `s3-course-lesson03-task` bucket. Compare `HeadBucket` and `ListBuckets` before and after removal.
2. Classify `backup-2026`, `Backup-2026`, `user_files`, `my.bucket` and `192.168.0.1` using the naming rules. Which two pass the syntax checks?
3. Compare maintaining 10,000 user prefixes with maintaining 10,000 buckets. Identify where you would apply a shared retention rule and where you would express user-specific permissions.
