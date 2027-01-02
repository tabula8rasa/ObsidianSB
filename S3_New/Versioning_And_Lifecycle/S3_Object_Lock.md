---
title: "S3 Object Lock"
aliases:
  - "Object Retention"
  - "S3 Legal Hold"
tags:
  - s3
  - rustfs
  - object-lock
  - versioning
---

# S3 Object Lock

**Object Lock** implements write once, read many (WORM) protection for individual object versions. You can protect yesterday’s `report.txt` from permanent deletion while allowing today’s upload to become current.

## What the bucket enables

The bucket needs [[S3_Versioning|versioning]] enabled and Object Lock active. Enabling the capability allows protection to be assigned. Check the actual version before assuming it is protected.

- **Default retention** sets a mode and duration in days or years for newly created versions without explicit retention.
- **Object retention** records a mode and `RetainUntilDate` for one `VersionId`.
- **Legal hold** applies independently to a selected version and has no expiry date.

Two versions under one key can therefore have different protection.

## Governance retention

`GOVERNANCE` blocks ordinary requests to delete a version permanently or shorten its retention. The retention period can be extended. An administrative exception requires **both** the `s3:BypassGovernanceRetention` permission and an explicit `x-amz-bypass-governance-retention: true` request header.

This mode protects against accidental deletion where an authorized exception may be necessary. Reaching `RetainUntilDate` removes the time restriction without initiating a delete.

## Compliance retention

In `COMPLIANCE` mode even an administrator cannot permanently delete the version through the API before its retention date. A caller may extend the date but cannot shorten it or switch to a weaker mode during the protected period.

Use this mode when a fixed period of immutability is required. After the date, check for any independent hold before attempting deletion.

## Legal hold

With `LegalHold = ON`, the version remains protected indefinitely. An authorized user must explicitly set it to `OFF`. A governance bypass leaves a legal hold in force. When both restrictions apply, permanent deletion requires **both** to be cleared or otherwise satisfied.

## What happens to a protected report

| Operation | Observable result |
| --- | --- |
| Upload another `report.txt` | A new version becomes current. The older version keeps its protection. |
| Delete the key without a version ID | A delete marker can hide the protected version. The bytes remain. |
| Delete the protected version by ID | The service rejects permanent deletion while protection applies. |
| Remove the current delete marker | The preceding entry becomes current again. If it contains data, an ordinary read can retrieve it. |

A delete marker inherits no retention or legal hold from the data versions beneath it. An ordinary read that returns `404` therefore says little about whether a protected version still exists.

## How lifecycle rules interact with protection

[[S3_Lifecycle|Current expiration]] can put a marker above a protected current version. Noncurrent expiration cannot permanently delete the older version while retention or a legal hold blocks removal. Marker cleanup cannot release those restrictions.

A supported tier transition preserves the version ID and its protection, whether the version is current or noncurrent. When retention ends, an explicit delete or applicable expiration rule must still act to remove the data.

## Check your understanding

Suppose a report has compliance retention through June and a legal hold remains active in July. Can lifecycle remove that version in July? The hold still blocks it. Releasing the hold makes deletion possible, subject to permissions and any applicable lifecycle action.

## Sources

- [AWS — Locking objects with Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)
- [AWS — Lifecycle and delete markers with Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)
- [RustFS — Object immutability](https://rustfs.org/features/worm/)
- [RustFS — Data lifecycle management and tiering](https://rustfs.org/features/lifecycle/)
