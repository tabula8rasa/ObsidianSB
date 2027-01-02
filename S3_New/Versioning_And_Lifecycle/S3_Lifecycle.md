---
title: "S3 Lifecycle"
aliases:
  - "Lifecycle Rules"
  - "S3 Expiration and Transition"
tags:
  - s3
  - rustfs
  - lifecycle
---

# S3 Lifecycle

**Lifecycle rules** select objects in a bucket and schedule actions by age. For `reports/january.csv`, a rule might move the bytes to a colder storage tier after 30 days, hide the key after 90 days and remove old data versions after a further 14 days.

This example assumes [[S3_Versioning|versioning]] is `Enabled`. A **current** entry is the one a normal `GET` selects. An older version becomes **noncurrent** when a new upload or a delete marker replaces it. A **delete marker** has no object data. While it is current, an ordinary read can return `404` even though older data versions still exist.

## Expiring the current version

`Expiration.Days` counts from the creation of the current data version. When RustFS processes the action, a delete marker becomes current. The former current version becomes noncurrent and remains readable by `versionId`.

A marker already at the top of the history does not trigger another marker. If it is the only remaining entry, it may qualify for cleanup.

## Expiring a noncurrent version

> [!warning] Noncurrent expiration permanently removes data
> `NoncurrentDays` counts from the moment the version **lost current status**. The action deletes that particular version without adding a marker or altering the current entry.

Suppose a second upload replaces the January report after five days. The first version starts its 14-day noncurrent clock on day five. It can therefore become eligible for removal around day 19, even though the current-version expiration setting is 90 days.

For a version previously moved to a remote tier, RustFS also initiates cleanup in that tier. Physical cleanup runs asynchronously. [[S3_Object_Lock|Retention and legal holds]] can prevent permanent deletion.

## Cleaning up a lone marker

An **expired object delete marker** is the current marker left as the only entry for a key. `ExpiredObjectDeleteMarker` can remove it without waiting for a separate `Days` threshold. It leaves data versions in place and does not sweep every historical marker.

With only `Expiration.Days` configured, a lone marker may also qualify for age-based cleanup. A dedicated cleanup action avoids waiting for that age.

In the RustFS Console used for this example, *Current Version + Delete Marker Handling* produced two rules, one for `Expiration.Days` and one for `ExpiredObjectDeleteMarker`. *Non-current Version + Delete Marker Handling* could put both actions in one rule. Inspect the saved configuration on your build.

## Moving data between tiers

| Action | Clock starts when | Effect on RustFS |
| --- | --- | --- |
| Current transition | The current version is created | Moves that version’s data from the hot store to the selected tier. The version stays current. |
| Noncurrent transition | A newer entry supersedes the version | Moves only the older version’s data. A read by its ID still reaches those bytes. |

RustFS retains local metadata and routes reads through the original S3 endpoint to the remote tier. The key and version ID stay the same. Transition leaves neighboring versions alone. Markers have no payload to move.

## Combining actions

- Schedule transitions before expiration. When both actions are eligible together, the RustFS behavior described in the course gives expiration priority.
- Current expiration starts the noncurrent clock for the former data version. That version may qualify for further lifecycle actions. Moving data to a cold tier does not cancel expiration.
- The RustFS implementation covered here allows one initial automatic transition per version. Overlapping rules cannot build a `HOT → WARM → COLD` chain.
- Limit scope by prefix or tags. Without filters a rule can cover the whole bucket. Delete marker cleanup cannot use a tag filter.
- Lifecycle processing is asynchronous. A date determines eligibility. Confirm completion by inspecting the version history and tier details.

## Check the timeline

Assume there is no overwrite and RustFS processes current expiration on day 92. With a noncurrent lifetime of 14 days, the data version becomes eligible around day 106. Before then, an ordinary read can already fail while a version-specific read succeeds.

## Sources

- [AWS — Expiring objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-expire-general-considerations.html)
- [AWS — Examples of S3 Lifecycle configurations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-configuration-examples.html)
- [RustFS — Tier / ILM Transition Debugging Guide](https://github.com/rustfs/rustfs/blob/main/docs/operations/tier-ilm-debugging.md)
