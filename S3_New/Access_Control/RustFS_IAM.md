---
title: "RustFS Identity and Access Management"
aliases:
  - "RustFS Service Accounts"
  - "RustFS STS"
  - "RustFS IAM"
  - "RustFS — безопасность и права"
tags:
  - rustfs
  - s3
  - iam
  - security
  - sts
---

# RustFS Identity and Access Management

**RustFS identity and access management (IAM)** separates who makes a request, how they prove their identity and what they may do. For example, a service account can sign a permitted S3 request yet fail to sign in through **Key Login** because the Console requests a temporary session.

## Policies and resources

A policy is a named JSON document. In the following example the name identifies a document that permits reads by known object key.

```text
Name = "lesson12-readonly"
Document = { ... JSON ... }
```

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject"],
      "Resource": ["arn:aws:s3:::lesson12-private/*"]
    }
  ]
}
```

- `Effect` grants or denies access.
- `Action` selects operations such as `s3:GetObject`, `s3:PutObject` and `admin:CreateUser`. RustFS also has administrative, security token service (STS) and key management service (KMS) permissions.
- `Resource` scopes the rule to the listed resources. The wildcard here covers objects in one bucket.

Attach the policy to a user or group to make it effective. This minimal example omits the separate list grant in [[S3_Access_Control|the bucket access experiment]]. Bucket policies attach to the resource and may also affect the outcome.

For an ordinary user, an applicable explicit deny takes precedence. An applicable allow works subject to remaining restrictions. Without a matching grant the default is denial. You need no blanket deny to express this default.

## Access Keys in Console

A pair created under **Access Keys** belongs to a parent identity. This **service account** can have a separate lifetime and narrower permissions.

| Field | Meaning |
| --- | --- |
| Access Key | Identifier of the generated pair |
| Secret Key | Secret used for [[S3_Signature_V4\|SigV4]] signing |
| Expiry | Optional automatic expiration date |
| Name and Description | Optional human-readable labels for purpose and owner |
| Use main account policy | Inherit the parent's permissions |

RustFS can generate the pair. Leaving Expiry empty sets no automatic expiration. With inheritance enabled, a privileged parent's child key can have extensive rights. A separate service account policy restricts the parent permissions to their intersection with that document. If the parent can read and write and the child allows only `GetObject`, that key can read but cannot upload.

### Why a working S3 key may fail in Console

The Console implementation referenced below uses the following flow for **Key Login**.

```text
Access key + secret
    ↓
STS AssumeRole
    ↓
Temporary access key + secret + session token
    ↓
Console signs subsequent requests with SigV4
```

RustFS documents a restriction on service accounts initiating `AssumeRole`. An inherited `admin:*` grant does not change the credential type. The primary pair of an eligible IAM user or root can start the session. Confirm the server version, Console version and exact error before attributing a particular login failure to this restriction.

In a [[RustFS_Local_Deployment|local lab]], configure a separate [[S3_AWS_CLI_Setup|AWS CLI profile]]. Enter the generated pair when prompted and select `us-east-1`.

```bash
aws configure --profile test-service-key
```

```bash
aws --profile test-service-key \
  --endpoint-url http://127.0.0.1:9000 \
  s3api list-buckets
```

A successful response proves the pair can list buckets. If the key has only object-read permission, instead request a known permitted key. A list denial alone cannot establish that the credentials are invalid. Neither test exercises the Console login flow.

## Independent users and root

An IAM user has its own key pair and policy attachments. For example, `lesson12-reader` may have the same access key ID as its username, a private secret, the single policy `lesson12-readonly` and no groups.

For built-in RustFS users, the **Username** maps to the access key ID and **Password** maps to the signing secret. The administrative API illustrates the mapping with this request path and schematic payload. The string below is a placeholder.

```http
PUT /rustfs/admin/v3/add-user?accessKey=alice
```

```json
{
  "secretKey": "alice-secret",
  "status": "enabled"
}
```

AWS IAM treats a web console password and programmatic access keys separately. In this RustFS example, `alice` and her secret also serve as the signing pair.

The **root account** comes from server startup configuration. It may be absent from **Users**. Console is a client and requires no special user named `rustfs-console`.

```dotenv
RUSTFS_ACCESS_KEY=admin
RUSTFS_SECRET_KEY=your-strong-secret
```

The original lab describes a fallback of `rustfsadmin` for both fields when unspecified. Set unique secrets explicitly and reserve root for setup and recovery. Root has owner privileges outside ordinary IAM identity checks. Applicable bucket policies can still constrain S3 operations, subject to documented exceptions for policy administration.

## User groups

Assign the shared policy once to a group when Alice, Bob and Charlie all need read access.

```text
Group: readers
├── Policy: lesson12-readonly
└── Users: alice, bob, charlie
```

Direct and group grants accumulate subject to applicable explicit denies. Changing a group policy affects every member. Groups hold no signing credentials. Root and temporary STS identities cannot join a group in this model.

## Temporary credentials and STS Login

A client requests a session from the STS API on the RustFS S3 endpoint. With `AssumeRole`, it signs using an eligible long-term pair. With `AssumeRoleWithWebIdentity`, it presents an external [[RustFS_OIDC|OpenID Connect token]]. RustFS checks the caller and permissions before issuing a session.

The STS wire response is XML. This illustrative JSON shows its fields using fictitious values.

```json
{
  "AccessKeyId": "TEMP_ACCESS_KEY",
  "SecretAccessKey": "TEMP_SECRET_KEY",
  "SessionToken": "TEMP_SESSION_TOKEN",
  "Expiration": "2026-10-21T12:00:00Z"
}
```

The course documents a default of one hour and a range of 15 minutes to 12 hours. Check the limits in the installed build. To use **STS Login**, obtain a session first, then supply all three values from that session.

| Console field | Temporary value |
| --- | --- |
| STS Username | `AccessKeyId` |
| STS Key | `SecretAccessKey` |
| STS Session Token | `SessionToken` |

## Choose the right identity

| Need | Mechanism |
| --- | --- |
| Define permitted or forbidden actions | Policy |
| Give an application a constrained child key | Service account |
| Create a separate identity | IAM user |
| Share grants across users | User group |
| Limit the lifetime of issued credentials | STS session |

Check your choice by explaining which identity owns the key, which policy grants the operation and whether the client must obtain a new session.

## Sources

- [RustFS users, groups and policies](https://docs.rustfs.com/en/security-compliance/iam/policies)
- [RustFS service accounts and STS](https://docs.rustfs.com/en/security-compliance/iam/sts)
- [Console authentication context](https://github.com/rustfs/console/blob/main/contexts/auth-context.tsx)
- [Console AssumeRole call](https://github.com/rustfs/console/blob/main/lib/sts.ts)
- [RustFS credential management](https://docs.rustfs.com/en/operations/credentials)
- [Console login form](https://github.com/rustfs/console/blob/main/app/%28auth%29/auth/login/page.tsx)
