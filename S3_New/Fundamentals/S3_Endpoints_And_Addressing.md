---
title: "S3 Endpoints and Addressing"
aliases:
  - "S3 Addressing Styles"
  - "S3 Endpoint and Region"
tags:
  - s3
  - rustfs
  - http
  - aws-cli
  - course
---

# S3 Endpoints and Addressing

An **endpoint** selects the service that receives a request. The address `s3://reports/docs/a.txt` supplies a bucket and a key, but two independent RustFS deployments can each have an object at that address.

## Locate the bucket in an HTTP request

| Addressing style | Example URL | Where the bucket appears |
| --- | --- | --- |
| Path style | `http://127.0.0.1:9000/reports/docs/a.txt` | First path component |
| Virtual hosted style | `https://reports.s3.us-east-1.amazonaws.com/docs/a.txt` | First component of the host name |

Both examples use `docs/a.txt` as the key. They illustrate different services. Sending a request to the second host would contact AWS. For local practice, use the first endpoint and keep the AWS example on paper.

Path style works with the loopback IP in the lab. Virtual hosting requires the bucket host name to resolve to the service and, for HTTPS, a certificate valid for that host. The RustFS Console on `9001` serves a web interface. Direct [[S3_API|API requests]] go to `9000` in the default lab.

## Choose the signing region

In AWS the region matters for bucket placement and request signing. In a standalone RustFS lab, `us-east-1` is a signing and compatibility setting. Changing it leaves the data on the same local volume. If a request fails, inspect the endpoint and signing region separately.

## Verify the destination before writing

Use a local profile configured as described in [[S3_AWS_CLI_Setup|AWS CLI setup]]. These checks only read configuration and list buckets.

```fish
aws configure get region --profile rustfs-lab
aws configure get s3.addressing_style --profile rustfs-lab
aws --profile rustfs-lab --endpoint-url http://127.0.0.1:9000 s3api list-buckets
```

Expect `us-east-1` and `path`. Compare the bucket names with the local Console using the same identity. If they differ, check the port, scheme and credentials before uploading.

**Exercise.** Write both URL forms for bucket `reports` and key `2026/october.csv`. Identify the host and path that would be signed in each request. Explain why changing the host in an existing [[S3_Presigned_URLs|presigned URL]] can invalidate its signature.
