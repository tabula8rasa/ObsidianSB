---
title: "S3 Access Control"
aliases:
  - "S3 Authorization"
  - "S3 Policies"
  - "S3: урок 12"
tags:
  - s3
  - rustfs
  - iam
  - policies
  - course
---

# S3 Access Control

**Authentication** identifies the caller. **Authorization** determines whether that caller may perform a particular action on a particular resource. A reader can download `lesson12-private/hello.txt` and still receive `AccessDenied` for the same key in `lesson12-other`.

## How permissions map to requests

Identity and access management (IAM) represents people and applications as identities. Assign policies directly to users or through groups. Grant each application only the actions it needs. RustFS checks every request, so hiding the Delete button cannot prevent an API call.

Each policy statement gives an `Effect` (`Allow` or `Deny`), an `Action` and a `Resource`. Consider this identity policy.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::lesson12-private"
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::lesson12-private/*"
    }
  ]
}
```

An Amazon Resource Name (ARN) identifies a resource independently of its network address. The first ARN identifies a bucket. The suffix `/*` in the second covers objects inside it.

| API request | Required permission in this example | Resource |
| --- | --- | --- |
| `ListObjectsV2` | `s3:ListBucket` | Bucket |
| `GetObject` | `s3:GetObject` | Object |
| `PutObject` | `s3:PutObject` (absent) | Object |

A caller who knows a key can retrieve it without first listing the bucket. Listing alone reveals keys without granting access to the bytes.

## Where rules apply

An **identity policy** describes what a user or group can do. A **bucket policy** attaches to a resource and names the caller in `Principal`. For an ordinary user, a missing applicable grant means denial. An applicable explicit deny takes precedence over an allow. Additional AWS restrictions such as organization policies can also prevent access.

Access control lists (ACLs) provide separate grants for buckets and objects. New general purpose AWS S3 buckets default to `Bucket owner enforced`, which disables ACLs. Check support for ACLs and policy conditions in your RustFS build.

AWS IAM spans multiple AWS services. [[RustFS_IAM|RustFS IAM]] has its own identity store and administrative API. Use RustFS Console for user management. Pointing an S3 client at RustFS does not make `aws iam create-user` a RustFS administration command.

> [!warning] Keep the test buckets private
> A public policy with `Principal: "*"` can expose data. Diagnose the caller, action, resource and applicable denies before changing any access rules.

## Test a read-only user on RustFS

Use a [[RustFS_Local_Deployment|local RustFS instance]], admin access to Console and the [[S3_AWS_CLI_Setup|AWS CLI]] in a separate fish shell. Use fresh bucket names and a scratch directory.

### 1. Prepare two identical objects

1. Sign in to `http://127.0.0.1:9001` as the lab administrator.
2. In **Browser → Create Bucket**, create `lesson12-private` and `lesson12-other`. Leave both private with no bucket policy.
3. Create `hello.txt` containing `Hello RustFS`. Use **Upload** in each bucket. Confirm both have a key named `hello.txt` so a missing object cannot explain the negative test.

### 2. Assign the policy

1. In **Policies → Create Policy** (or **Add Policy**), name the policy `lesson12-readonly`. Paste the JSON above and save.
2. In **Users → Create User**, enter `lesson12-reader` as the username or access key, set a unique secret and select **Enabled**. Store the secret privately.
3. Leave groups empty and assign only `lesson12-readonly`. If needed, open **Attached Policies** after creation. Skip the separate **Access Keys** page and broad policies such as `readonly`, `readwrite` and `consoleAdmin`.

### 3. Configure a separate profile

```fish
aws configure --profile lesson12-reader
```

Enter the reader's credentials when prompted.

```text
AWS Access Key ID: lesson12-reader
AWS Secret Access Key: <reader secret>
Default region name: us-east-1
Default output format: json
```

Clear conflicting variables in this disposable shell. Use the explicit reader profile on every request below.

```fish
set -e AWS_ACCESS_KEY_ID
set -e AWS_SECRET_ACCESS_KEY
set -e AWS_SESSION_TOKEN
set -e AWS_PROFILE
```

### 4. Check both sides of the boundary

**Read the allowed object.** Expect a local `downloaded.txt` containing `Hello RustFS`.

```fish
aws --profile lesson12-reader --endpoint-url http://127.0.0.1:9000 s3api get-object --bucket lesson12-private --key hello.txt downloaded.txt
```

**Read the other bucket.** Expect `AccessDenied` because its object ARN falls outside the policy.

```fish
aws --profile lesson12-reader --endpoint-url http://127.0.0.1:9000 s3api get-object --bucket lesson12-other --key hello.txt forbidden.txt
```

**Upload to the first bucket.** Use a fresh key. Expect `AccessDenied` because the policy lacks `s3:PutObject`.

```fish
aws --profile lesson12-reader --endpoint-url http://127.0.0.1:9000 s3api put-object --bucket lesson12-private --key test.txt --body downloaded.txt
```

**List the first bucket.** Look for `hello.txt` in the JSON result.

```fish
aws --profile lesson12-reader --endpoint-url http://127.0.0.1:9000 s3api list-objects-v2 --bucket lesson12-private
```

## Check your understanding

- [ ] Both reads used the same credentials and key. Only the allowed bucket returned data.
- [ ] Listing succeeded and writing failed. Explain why a bucket ARN and an object ARN are both necessary.
- [ ] Remove the listing grant from this test policy, predict both read and list results, repeat the calls and restore the grant.
- [ ] If an unexpected request succeeds, inspect the active profile, environment, groups, inherited policies and bucket policy. Identify the extra grant.

For a separate experiment that changes only the signing secret, see [[S3_Signature_V4|S3 request signatures]].

## Sources

- [AWS permissions for S3 operations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html)
- [AWS policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [AWS bucket policies](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-policies.html)
- [AWS access control lists](https://docs.aws.amazon.com/AmazonS3/latest/userguide/managing-acls.html)
- [RustFS IAM](https://docs.rustfs.com/en/security-compliance/iam)
- [RustFS users and policies](https://docs.rustfs.com/en/security-compliance/iam/policies)

The original course materials record a documentation check on 2026-10-20.
