---
title: "S3 Object Keys and Listing"
aliases:
  - "ListObjectsV2"
  - "S3 Prefixes and Delimiters"
tags:
  - s3
  - rustfs
  - object-storage
  - course
---

# S3 Object Keys and Listing

A **key** is the complete name of an object in a bucket. In a general purpose S3 bucket, `docs` and `docs/a.txt` can coexist because the key space is flat.

## How clients display folders

A **prefix** filters names by their first characters. The prefix `lesson05/` does not need to exist before you write `lesson05/docs/a.txt`. A **delimiter** groups matching keys at the next occurrence of a character, usually `/`.

```text
lesson05/root.txt       → Contents
lesson05/docs/a.txt     ┐
lesson05/docs/b.txt     ┘ CommonPrefixes → lesson05/docs/
lesson05/photos/a.txt   → CommonPrefixes → lesson05/photos/
```

A group need not correspond to a stored object. A Console can also create a zero-byte marker whose key ends in `/`. Check the ungrouped listing to distinguish the two. A prefix only affects access if an applicable [[S3_Access_Control|policy]] uses it.

## Read one page at a time

`ListObjectsV2` returns a listing without downloading object bodies.

| Field | Meaning |
| --- | --- |
| `Prefix` and `Delimiter` | Filter and group keys on the server |
| `Contents` and `CommonPrefixes` | Individual entries and groups |
| `MaxKeys` | Result limit per response, up to 1,000 in Amazon S3 |
| `IsTruncated` | Indicates that more results are available |
| `NextContinuationToken` | Opaque value for the next request |

Process the current page, then inspect `IsTruncated`. If true, pass the returned token as `ContinuationToken` while keeping the same filters. Continue until the flag is false. The AWS CLI normally handles pagination automatically. Use `--no-paginate` to inspect a single response.

## Compare grouping and pagination on RustFS

Use the [[S3_AWS_CLI_Setup|fish wrapper]] and a writable `s3-course-lesson1` bucket. Start with an unused `lesson05/` prefix so the four test writes do not overwrite other objects. The loop uses fish syntax.

```fish
printf 'lesson 05\n' > lesson05.txt
for key in lesson05/root.txt lesson05/docs/a.txt lesson05/docs/b.txt lesson05/photos/a.txt
    s3 s3api put-object --bucket s3-course-lesson1 --key $key \
      --body lesson05.txt > /dev/null
end
s3 s3api list-objects-v2 --bucket s3-course-lesson1 \
  --prefix lesson05/ --delimiter /
s3 s3api list-objects-v2 --bucket s3-course-lesson1 \
  --prefix lesson05/ --max-keys 2 --no-paginate
```

The grouped response should contain one entry in `Contents` and two groups in `CommonPrefixes`. The ungrouped request should return two keys and a continuation token. Copy the token exactly into the next request.

```fish
read -P 'Continuation token: ' token
s3 s3api list-objects-v2 --bucket s3-course-lesson1 \
  --prefix lesson05/ --max-keys 2 --no-paginate --continuation-token "$token"
```

Check that the two pages together contain each test key once. The final response should have `IsTruncated=false`.

A listing tells you which keys exist. For an analytical dataset, deciding which files belong to the current table can require a [[S3_Data_Lake_And_S3_Tables|table catalog and snapshot]].

## Exercises

1. List `lesson05/docs/` with and without the delimiter. Why can the two results now contain the same individual keys?
2. Repeat with `--max-keys 1`. Count requests and compare the returned tokens.
3. Design a PostgreSQL lookup by `owner_id` and display name that returns a bucket and key. `ListObjectsV2` cannot filter on arbitrary [[S3_Object_Metadata_And_Tags|user metadata]], so decide when the application must update its index.
