---
title: "S3 with RustFS"
aliases:
  - "S3 Knowledge Base"
  - "S3 and RustFS"
tags:
  - s3
  - rustfs
  - object-storage
  - course
---

# S3 with RustFS

Choose a task or browse a topic. **S3** notes explain API behavior through RustFS examples. **RustFS** notes describe a particular implementation, its Console or its storage layout. Each experiment lists the setup it needs.

## Find a task

| I need to… | Start here | Check next |
| --- | --- | --- |
| Locate an object without listing the whole bucket | [[S3_Object_Keys_And_Listing\|Prefixes and pagination]] | [[S3_Object_Metadata_And_Tags\|Searchable attributes]] |
| Move an object safely | [[S3_CopyObject_And_Move\|Copy and verify]] | [[S3_Concurrent_Writes\|Concurrent changes]] |
| Transfer a file larger than available memory | [[S3_Streaming\|Stream the bytes]] | [[S3_Multipart_Upload\|Upload in parts]] |
| Resume a download after an interruption | [[S3_Range_Requests\|Read a range]] | [[S3_Conditional_Requests\|Check the representation]] |
| Verify downloaded bytes | [[S3_Checksums\|Compare checksums]] | [[S3_ETag\|Understand ETag limits]] |
| Recover an overwritten report | [[S3_Versioning\|Find a version]] | [[S3_Lifecycle\|Check expiration]] |
| Protect a version from deletion | [[S3_Object_Lock\|Retention and legal hold]] | [[S3_Access_Control\|Permissions]] |
| Allow a browser to upload directly | [[S3_Presigned_URLs\|Delegate a request]] | [[S3_CORS\|Check browser access]] |
| Diagnose a failed request | [[S3_Errors_Retries_And_Timeouts\|Classify the error]] | [[S3_Signature_V4\|Verify signing inputs]] |
| Choose who manages encryption keys | [[S3_Encryption_Overview\|Encryption options]] | [[S3_SSE_S3_vs_SSE_KMS\|Compare key selection]] |
| Copy data to another deployment | [[S3_Bucket_Replication\|Replicate a bucket]] | [[RustFS_Site_Replication\|Replicate a site]] |
| Investigate an unavailable cluster | [[RustFS_Consistency_And_Quorum\|Check quorum]] | [[RustFS_Cluster_Failures_And_Healing\|Restore a lab node]] |

## Lab environments

- [[RustFS_Local_Deployment|Run a single RustFS instance]] and verify persistence with a test upload.
- [[S3_AWS_CLI_Setup|Set up the AWS CLI]] for signed local requests. In fish, the first `s3` in `s3 s3api` is a wrapper.
- [[RustFS_Cluster_Deployment|Deploy a four-node cluster]] for failure tests and benchmarks.

Bucket and site replication have their own topologies. Check for port conflicts before starting a second lab. Names such as `s3-course-lesson1` are literal resources shared with the course examples. They do not imply a reading order.

## Browse by topic

### Fundamentals

- [[S3_Object_Storage|Object storage]] · buckets, keys, bodies and versions
- [[S3_API|S3 API]] · HTTP methods, headers and responses
- [[S3_Endpoints_And_Addressing|Endpoints and addressing]] · regions, hosts and paths

### Buckets

- [[S3_Buckets|Bucket operations]] · names, isolation and empty-bucket checks

### Objects

- [[S3_Object_Operations|Write, inspect, download and delete an object]]
- [[S3_Object_Keys_And_Listing|Keys, prefixes, delimiters and pagination]]
- [[S3_Object_Metadata_And_Tags|Metadata and tags]]
- [[S3_CopyObject_And_Move|Server-side copies and moves]]
- [[S3_Batch_Delete|Batch deletion and partial failures]]

### Data transfer

- [[S3_Multipart_Upload|Start, complete or abort a multipart upload]]
- [[S3_Range_Requests|Read byte ranges]]
- [[S3_Streaming|Stream data with bounded memory]]

### Data integrity

- [[S3_ETag|ETag and representation identity]]
- [[S3_Checksums|Checksums and byte comparisons]]
- [[S3_Conditional_Requests|Conditional requests]]
- [[S3_Concurrent_Writes|Concurrent writes and lost updates]]

### Versioning and lifecycle

- [[S3_Versioning|Versions, delete markers and recovery]]
- [[S3_Lifecycle|Expiration and storage transitions]]
- [[S3_Object_Lock|Object Lock, retention and legal hold]]

### Access control

- [[S3_Access_Control|Policies, actions and resources]]
- [[S3_Signature_V4|Signature Version 4]]
- [[S3_Presigned_URLs|Presigned URLs]]
- [[RustFS_IAM|RustFS users, groups, access keys and temporary credentials]]
- [[RustFS_OIDC|RustFS sign-in with OpenID Connect]]

### Encryption

- [[S3_Encryption_Overview|Encryption in transit and at rest]]
- [[S3_TLS|TLS and certificates]]
- [[S3_KMS_And_Envelope_Encryption|Key management and envelope encryption]]
- [[S3_SSE_S3|SSE-S3 with storage-managed keys]]
- [[S3_SSE_KMS|SSE-KMS with Vault]]
- [[S3_SSE_C|SSE-C with customer-provided keys]]
- [[S3_SSE_S3_vs_SSE_KMS|Choosing between SSE-S3 and SSE-KMS]]

### Integrations

- [[S3_CORS|Browser requests and preflight checks]]
- [[S3_Event_Notifications|Event notifications and webhook delivery]]

### SDK and clients

- [[S3_Python_boto3|Connect to RustFS with Python and boto3]]
- [[S3_Errors_Retries_And_Timeouts|Errors, retries, timeouts and backoff]]

### Replication

- [[S3_Bucket_Replication|Two independent RustFS instances and bucket replication]]
- [[RustFS_Site_Replication|Two clusters, shard placement and site replication]]

### RustFS architecture

- [[RustFS_Physical_Storage|From an object key to physical storage]]
- [[RustFS_Erasure_Coding|Erasure coding and redundant copies]]
- [[RustFS_Cluster_Architecture|Nodes, endpoints, pools and erasure sets]]
- [[RustFS_Consistency_And_Quorum|Consistency and quorum]]

### RustFS operations

- [[RustFS_Cluster_Failures_And_Healing|Node failures and healing]]
- [[RustFS_Capacity_And_Scaling|Usable capacity, expansion and rebalancing]]
- [[RustFS_Performance_Benchmarking|PUT and GET benchmarks]]

### Data lake

- [[S3_Data_Lake_And_S3_Tables|Data lakes, S3 Tables and the RustFS Iceberg catalog]]
