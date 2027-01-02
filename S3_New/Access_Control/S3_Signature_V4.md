---
title: "S3 Signature Version 4"
aliases:
  - "SigV4"
  - "AWS Signature Version 4"
  - "S3: урок 13"
tags:
  - s3
  - rustfs
  - authentication
  - sigv4
  - course
---

# S3 Signature Version 4

**AWS Signature Version 4 (SigV4)** lets a server verify that a caller possesses the secret for an access key and that the signed parts of the request match. A valid signature can still accompany an `AccessDenied` response if the caller cannot list the bucket.

## What the server verifies

The **access key ID** identifies a credential. The **secret access key** participates in the signature calculation and stays out of the request headers. The server looks up the credential and checks the signature against the received request. [[S3_Access_Control|Authorization]] then determines which actions the identity can perform. Check the S3 error code because HTTP `403` alone can describe either failure.

RustFS uses `RUSTFS_ACCESS_KEY` and `RUSTFS_SECRET_KEY` for the administrative pair. Prefer a restricted user for routine experiments.

> [!warning] Protect the connection and the trace
> A signature leaves the request readable. Use [[S3_TLS|HTTPS]] outside this loopback lab. Debug logs may expose credentials or session details. Keep them private and delete them after inspection.

## From HTTP request to Authorization header

1. The client constructs a **canonical request** from the HTTP method, path, query parameters, selected headers and a payload representation.
2. It builds a string to sign and derives a signing key scoped to the date, region and service.
3. It calculates a hash-based message authentication code with SHA-256 (HMAC-SHA256) and sends the signature with the request.

| Field | What to look for |
| --- | --- |
| `Credential` | Key ID and scope such as `YYYYMMDD/us-east-1/s3/aws4_request` |
| `SignedHeaders` | Header names covered by the signature |
| `Signature` | Computed authentication code |
| `x-amz-date` | Request timestamp, sent separately from `Authorization` |

Clock skew can prevent verification. A proxy that rewrites the signed host or path can invalidate a signature. S3 also supports modes such as `UNSIGNED-PAYLOAD`. Check the selected mode before assuming every payload byte was hashed. An [[S3_ETag|object ETag]] serves a separate purpose.

## Temporary sessions

AWS Security Token Service (STS) issues an ID, secret, session token and expiration. Header-authenticated requests include the token in `x-amz-security-token`. The key pair alone is insufficient. Renew the complete set when it expires. Session duration limits exposure while permissions limit actions.

RustFS documents `AssumeRole` and temporary credentials. Verify the intended [[RustFS_IAM|STS flow]] against your installed version. The test below uses a static lab profile.

## Compare two signed requests

Use fish, [[S3_AWS_CLI_Setup|AWS CLI]] and a local `rustfs-lab` profile with permission to list `s3-course-lesson1` in `us-east-1`. Substitute your profile and bucket consistently. Work in a private directory.

```fish
aws --profile rustfs-lab --endpoint-url http://127.0.0.1:9000 \
  s3api list-objects-v2 --bucket s3-course-lesson1 --max-keys 1 \
  --debug 2>sigv4-debug.log
```

Confirm success first. If the call fails, check the endpoint, bucket, profile and grants before continuing. In `sigv4-debug.log`, find `CanonicalRequest`, `StringToSign` and the visible fields of `Authorization`. Match the method, path and scope. Redaction varies by client version.

Keep the key ID and region fixed and use a deliberately incorrect secret for one process only.

```fish
env AWS_ACCESS_KEY_ID=(aws configure get aws_access_key_id --profile rustfs-lab) \
  AWS_SECRET_ACCESS_KEY=deliberately-wrong AWS_SESSION_TOKEN= \
  aws --endpoint-url http://127.0.0.1:9000 --region us-east-1 \
  s3api list-objects-v2 --bucket s3-course-lesson1 --max-keys 1
```

Expect a failed signature check, typically `SignatureDoesNotMatch`. Record the actual code and remove the debug log. Changing only the secret isolates authentication from permissions.

## Self-check

- [ ] Explain why changing the object key changes the canonical request.
- [ ] Give an example of a valid signature with insufficient permissions.
- [ ] Identify which fields a client must refresh after a session expires.

[[S3_Presigned_URLs|Presigned URLs]] carry signing parameters in the query string.

## Sources

- [AWS Authorization header](https://docs.aws.amazon.com/AmazonS3/latest/developerguide/sigv4-auth-using-authorization-header.html)
- [AWS SigV4 calculation](https://docs.aws.amazon.com/AmazonS3/latest/developerguide/sig-v4-header-based-auth.html)
- [AWS temporary credentials](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_use-resources.html)
- [RustFS credential management](https://docs.rustfs.com/en/operations/credentials)
- [RustFS service accounts and STS](https://docs.rustfs.com/en/security-compliance/iam/sts)

The original course materials record a documentation check on 2026-10-20.
