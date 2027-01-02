---
title: "S3 Versioning"
aliases:
  - "Object Versioning"
  - "S3: урок 11"
tags:
  - s3
  - rustfs
  - versioning
  - course
---

# S3 Versioning

**Versioning** preserves successive writes to one object key. If a client replaces `report.txt` by mistake, you can read the previous bytes and make them current again.

## How S3 selects a version

With versioning enabled, uploading a new `report.txt` makes that version **current**. The previous one becomes **noncurrent**. A normal `GET` selects the current entry. To read a specific revision, supply the bucket, key and `versionId`.

The server assigns an opaque `VersionId`. Save it as returned. Its value cannot be inferred from the filename, modification time or [[S3_ETag|ETag]]. Clients cannot increment it to find the next revision.

## What the bucket setting changes

A new AWS S3 bucket starts unversioned. Once enabled, versioning can be suspended (`Suspended`). Suspension preserves existing history and does not restore the original unversioned state. Objects that predate activation keep a `null` version. S3 cannot reconstruct earlier overwrites.

AWS accounts for each stored version as a whole object. Plan how long to keep old revisions using [[S3_Lifecycle|lifecycle rules]]. The API leaves the physical layout of bytes to the implementation.

## What deletion means

In an `Enabled` bucket a `DELETE` without a version ID adds a **delete marker**. While the marker is current, a normal AWS S3 `GET` returns `404` to a caller with listing permission. An authorized caller can still read a retained version by ID.

`ListObjectsV2` shows visible keys. `ListObjectVersions` separates `Versions` from `DeleteMarkers`. Look at `IsLatest` in **both** lists. Repeating a plain delete can stack another marker on top of the first.

## Recover a file in RustFS

Use a [[RustFS_Local_Deployment|local RustFS instance]], its Console and the [[S3_AWS_CLI_Setup|AWS CLI]] with a local profile. Record the image tag or digest. Console labels vary by build. If a call fails, capture its S3 error code and check permissions before concluding the operation is unsupported.

1. Create an empty bucket named `s3-course-lesson11` in the Console. Enable versioning **before** uploading anything. Keep other writers out of this bucket during the test.
2. Upload `report.txt` containing `first`. Replace the contents with `second` and upload again under the same key.
3. Open the versions view. Record both IDs and download both revisions to verify their contents.
4. Delete the test object without selecting a particular version. This hides the key. Check the history in the shell.

```fish
set -gx AWS_PROFILE rustfs-lab
aws --endpoint-url http://127.0.0.1:9000 s3api list-object-versions --bucket s3-course-lesson11 --prefix report.txt
```

Find the marker for **exactly** `report.txt` with `IsLatest: true`. Check that a plain download fails while an older version still downloads.

> [!warning] A version-specific delete is permanent
> Substitute the current **marker ID** for `MARKER_ID` below. Supplying a data version ID deletes those bytes from the version history. Versioning alone cannot undo that operation.

```fish
aws --endpoint-url http://127.0.0.1:9000 s3api delete-object --bucket s3-course-lesson11 --key report.txt --version-id 'MARKER_ID'
```

A plain download should now return `second`. To restore `first`, download the first version by ID and upload its contents to `report.txt`. That creates another current version while preserving history.

## Check your reasoning

- Why did deleting the marker reveal `second`? Check which entry immediately preceded the marker.
- How can you distinguish a hidden key from a permanently removed data version? Look up the original ID and read that exact version.
- Would retaining every revision on a single disk protect against disk failure? Consider which copies survive a disk loss.

## Result checklist

- [ ] I can distinguish a key, a data version and a delete marker.
- [ ] I can inspect history separately from the ordinary object listing.
- [ ] I restored visibility and checked the downloaded bytes.
- [ ] I can identify the permanent delete operation before issuing it.

Version history helps recover from logical mistakes. [[S3_Object_Lock|Object Lock]] can protect individual versions from deletion. Disaster recovery also requires a copy in an independent failure domain.

The original course checked the documentation on 2026-10-20. Verify the behavior of your installed RustFS build with the experiment.

## Sources

- [AWS — Versioning states](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html)
- [AWS — Versions and deletions](https://docs.aws.amazon.com/AmazonS3/latest/userguide/versioning-workflows.html)
- [AWS — Restoring a previous version](https://docs.aws.amazon.com/AmazonS3/latest/userguide/RestoringPreviousVersions.html)
- [RustFS — Versioning](https://docs.rustfs.com/en/administration/data/object/versioning)
