---
title: "S3 Presigned URLs"
aliases:
  - "Presigned GET and PUT URLs"
  - "S3: урок 14"
tags:
  - s3
  - rustfs
  - presigned-url
  - security
  - course
---

# S3 Presigned URLs

A **presigned URL** lets a recipient perform a specific S3 request for a limited time without receiving the signing secret. A photo service can authorize an avatar upload and let the browser send the bytes directly to RustFS.

## What the application delegates

The backend checks ownership before issuing the URL. It selects the bucket, key and operation. RustFS checks the signed request when the client uses it. The same pattern allows a private download after an application checks the viewer's rights.

[[S3_Signature_V4|SigV4]] binds the method, host, bucket, key, query parameters and signed headers. A GET signature cannot authorize PUT. If the signature includes `Content-Type`, the client must send the same value. Sign an endpoint the recipient can reach. Replacing an internal container hostname with a public name after signing changes `Host`.

The client library signs locally. Generating a URL tells you nothing about bucket existence, connectivity or the signer's actual permissions. Test the transfer itself.

> [!warning] Anyone holding the URL can attempt the request
> Keep URLs out of logs, tickets, analytics and shell history. Use HTTPS outside a loopback lab. Authorize the recipient before issuing each link.

## Expiration, reuse and replacement

With suitable long-lived credentials, AWS S3 SigV4 URLs can last up to seven days. A temporary session can end sooner. Credential revocation or a denying policy can cut access short. AWS evaluates the expiration at request start, so a download already in progress may continue. Record your RustFS version and test its behavior independently.

A link can be reused while valid. Repeated PUT requests can replace the current object or create new [[S3_Versioning|versions]]. Choose unique server-controlled keys. A client allowed to select someone else's avatar key could replace that avatar in seconds.

Use short lifetimes because this scheme has no universal per-link revocation operation. Validate the actual file size and format after upload before accepting it. For browser access, check [[S3_CORS|CORS]] separately.

## Upload and retrieve a test file

Use a [[RustFS_Local_Deployment|local RustFS instance]], a writable and readable `s3-course-lesson1` bucket, `curl`, fish and Python with [[S3_Python_boto3|boto3]]. Set `AWS_PROFILE` to your lab profile, such as `rustfs-lab`. The script uses the standard credential chain. Keep the secret out of the code.

Save this as `presign.py`.

```python
import boto3
from botocore.config import Config

s3 = boto3.client(
    "s3", endpoint_url="http://127.0.0.1:9000",
    region_name="us-east-1",
    config=Config(signature_version="s3v4",
                  s3={"addressing_style": "path"}),
)
for operation in ("put_object", "get_object"):
    print(s3.generate_presigned_url(
        operation,
        Params={"Bucket": "s3-course-lesson1", "Key": "lesson14/upload.txt"},
        ExpiresIn=300,
    ))
```

The script prints the PUT URL first and GET URL second. Capture them directly in fish. The test writes `lesson14/upload.txt`, so use a disposable bucket or a fresh test key.

```fish
set urls (python presign.py)
printf 'Temporary access\n' > upload.txt
set PUT_URL "$urls[1]"
set GET_URL "$urls[2]"
curl --fail-with-body -T upload.txt "$PUT_URL"
curl --fail-with-body "$GET_URL" -o downloaded.txt
cmp upload.txt downloaded.txt
```

The `-T` option selects PUT. Both transfers should succeed and `cmp` should produce no output. On failure, inspect the XML error code. Compare the signed method and host for a signature failure or check the signer's policy for an authorization failure. Keep the bucket private.

## Check the boundaries

1. Repeat GET immediately. It should still work.
2. Wait until five minutes after generation and reuse the same URL. Record the HTTP status and RustFS error code.
3. Explain why even a ten-second PUT URL can create an ownership problem.
4. Confirm that the recipient received identical bytes without receiving a secret access key.

## Sources

- [AWS S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [AWS S3 uploads with presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html)
- [AWS SigV4 query parameters](https://docs.aws.amazon.com/AmazonS3/latest/developerguide/sigv4-query-string-auth.html)
- [RustFS presigned GET and PUT with Python](https://docs.rustfs.com/en/developer/sdk/python)

The original course materials record a documentation check on 2026-10-20.
