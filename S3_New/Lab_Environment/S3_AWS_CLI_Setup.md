---
title: "AWS CLI Setup for RustFS"
aliases:
  - "RustFS CLI Profile"
  - "AWS CLI with fish"
tags:
  - s3
  - rustfs
  - aws-cli
  - http
  - course
---

# AWS CLI Setup for RustFS

Configure AWS Command Line Interface (CLI) v2 to sign requests for a local RustFS instance. The examples use `fish`, a profile named `rustfs-lab` and the [[S3_Endpoints_And_Addressing|path-style endpoint]] `http://127.0.0.1:9000`.

## Configure a dedicated profile

Use the credentials of a disposable local account. The [[RustFS_Local_Deployment|single-node lab]] stores its initial credentials in `.env`. If the profile name already exists, check which installation it belongs to before changing it.

```fish
aws --version
aws configure --profile rustfs-lab
aws configure set s3.addressing_style path --profile rustfs-lab
```

Enter the access key and secret key at the prompts. Use `us-east-1` for the region and `json` for output. Keep `~/.aws/config` and `~/.aws/credentials` private.

## Keep local commands on the local server

In a dedicated lab shell, select the profile for programs that read the AWS environment. Check the source of the active credentials with `aws configure list`. Existing credential environment variables can take precedence. Start with a clean shell if it selects a different identity.

```fish
set -gx AWS_PROFILE rustfs-lab
aws configure list
function s3
    aws --profile rustfs-lab --endpoint-url http://127.0.0.1:9000 $argv
end
```

The first `s3` in `s3 s3api list-buckets` is this fish function. It supplies the profile and endpoint and forwards the remaining arguments. To persist the function across shells, run `funcsave s3` only if that name is free to use. The exported profile setting lasts for this shell and its children.

> [!warning] The profile alone does not select the local endpoint
> Use the wrapper or pass `--endpoint-url` explicitly. For [[S3_Python_boto3|Python clients]], supply `endpoint_url` too. After enabling HTTPS, update the scheme and supply the local certificate with `--ca-bundle`.

## Verify the connection

```fish
s3 s3api list-buckets
s3 s3api list-buckets --query 'Buckets[].Name' --output text
s3 s3 ls
s3 s3api head-bucket --bucket s3-course-lesson1
echo $status
```

Look for `s3-course-lesson1` and status `0` immediately after the bucket check. If starting with a blank local server, create that test bucket in the Console or run `s3 s3api create-bucket --bucket s3-course-lesson1` once. A restricted account might be able to access its bucket without permission to list every bucket.

| Observation | What to check |
| --- | --- |
| Connection refused | Container state, protocol and API port |
| Signature error | Active profile, credentials, clock and signing region |
| Access denied | Requested operation, bucket, key and applicable policies |
| HTML instead of the expected S3 response | Whether the URL points to the Console |

## Inspect one request

Compare `s3 --debug s3api list-buckets` with `curl -i http://127.0.0.1:9000/`. Keep logs private. Identify the signed request, HTTP method and status. Explain why a successful [[S3_Signature_V4|signature check]] and permission to perform an operation are separate decisions.
