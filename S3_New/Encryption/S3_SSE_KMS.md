---
title: "S3 SSE-KMS with RustFS and Vault Transit"
aliases:
  - "SSE-KMS"
  - "RustFS Vault Transit"
  - "S3: урок 18"
tags:
  - s3
  - rustfs
  - security
  - kms
  - vault
  - sse-kms
  - course
---

# S3 SSE-KMS with RustFS and Vault Transit

**SSE-KMS** is server-side encryption with a key management service (KMS). A bucket rule or an individual upload can select the key ID that protects an object's data key. In this lab, `rustfs-default-key` names a HashiCorp Vault Transit key.

## Separate object bytes from key management

```text
Client → RustFS → encrypted object and wrapped data key
            |
            └──→ KMS → master key protecting the data key
```

On PUT, RustFS obtains a data encryption key (DEK), encrypts the object and stores a wrapped DEK with the metadata. On GET, RustFS needs to recover that DEK. Preserve older key versions after rotation while stored objects depend on them. See [[S3_KMS_And_Envelope_Encryption|envelope encryption]].

[[S3_SSE_S3|SSE-S3]] requests `AES256` and uses the RustFS default key. SSE-KMS requests `aws:kms` and permits explicit key selection. The API value works independently of the backend. RustFS documents `local`, `vault-kv2` and `vault-transit`.

## Read the SSE Configuration screen

Open **Server-Side Encryption (SSE) Configuration** in Console. The following settings describe the Vault Transit option. For Local and Vault KV2, check server startup options and the controls available in your build.

| Field | Meaning |
| --- | --- |
| KMS Status Overview | Shows backend type, configuration status and health |
| Default SSE Key | Identifier of an existing key. Keep the secret key material out of this field. |
| KMS Backend | Provider selected for key operations |
| Vault Server Address | Address reachable from inside RustFS |
| Vault Token | Secret authorizing RustFS to use Vault, separate from S3 credentials |
| Vault Namespace | Optional Vault namespace |
| Transit Mount Path | Path where the Transit engine is mounted |
| Skip TLS Verification | Disables validation of the Vault certificate. Leave it off. |
| Advanced TLS | Trusted certificate authority and mutual TLS settings |
| Advanced Settings | Resilience and KMS cache settings |

`NOT CONFIGURED` and `Default SSE Key: Not set` indicate missing configuration. **Refresh** reads status. **Save Configuration** records settings. Neither operation provisions the required Vault instance and key.

## Run an isolated Vault Transit lab

> [!warning] Use disposable data only
> Development mode uses an exposed example root token and volatile key storage. Restarting or losing this Vault instance can make every dependent object unreadable. Keep the experiment isolated from any existing encrypted data.

### 1. Create the key

Use a fresh [[RustFS_Local_Deployment|RustFS Docker Compose project]] with no valuable data. Merge the `vault` service under the existing `services` key alongside `rustfs`.

```yaml
services:
  vault:
    image: hashicorp/vault:1.19
    command: ["server", "-dev", "-dev-listen-address=0.0.0.0:8200"]
    environment:
      VAULT_DEV_ROOT_TOKEN_ID: "lab-only-token"
      VAULT_TOKEN: "lab-only-token"
      VAULT_ADDR: "http://127.0.0.1:8200"
    ports:
      - "127.0.0.1:8200:8200"
```

Start Vault, inspect its status, enable Transit and create the named key.

```bash
docker compose up -d vault
docker compose exec vault vault status
docker compose exec vault vault secrets enable transit
docker compose exec vault vault write -f transit/keys/rustfs-default-key
```

### 2. Connect RustFS

Enter the following values in **SSE Configuration**.

| Field | Lab setting |
| --- | --- |
| KMS Backend | HashiCorp Vault Transit Engine |
| Default SSE Key | `rustfs-default-key` |
| Vault Server Address | `http://vault:8200` |
| Vault Token | `lab-only-token` |
| Vault Namespace | Leave empty |
| Transit Mount Path | `transit` |
| Skip TLS Verification | Off |

Inside the RustFS container, `127.0.0.1` refers to RustFS itself. The Compose service name `vault` resolves to the neighboring container. Select **Save Configuration**, then **Refresh**.

If the backend remains unconfigured, check your version's startup configuration. The lab uses these entries in the existing RustFS service environment.

```yaml
RUSTFS_KMS_ENABLE: "true"
RUSTFS_KMS_BACKEND: "vault-transit"
RUSTFS_KMS_VAULT_ADDRESS: "http://vault:8200"
RUSTFS_KMS_VAULT_TOKEN: "lab-only-token"
RUSTFS_KMS_VAULT_MOUNT_PATH: "transit"
RUSTFS_KMS_DEFAULT_KEY_ID: "rustfs-default-key"
RUSTFS_KMS_ALLOW_INSECURE_DEV_DEFAULTS: "true"
```

Apply with `docker compose up -d` and check health again. The insecure development option is for this isolated test only. Use verified HTTPS and separately managed credentials for a persistent deployment.

### 3. Test the S3 API

When KMS is healthy, create a fresh bucket named `lesson18`. Use fish with a [[S3_AWS_CLI_Setup|lab AWS CLI profile]]. For a [[S3_TLS|TLS-enabled lab]], use the HTTPS endpoint and include `--ca-bundle tls/rustfs_cert.pem` on every call.

```fish
printf 'KMS test\n' > kms.txt
set EP http://127.0.0.1:9000
aws --endpoint-url $EP s3api put-object \
  --bucket lesson18 --key kms.txt --body kms.txt \
  --server-side-encryption aws:kms \
  --ssekms-key-id rustfs-default-key
aws --endpoint-url $EP s3api head-object \
  --bucket lesson18 --key kms.txt
```

Check the returned mode and key ID. Expect `aws:kms` and the configured key identifier where exposed. Verify the read path too.

```fish
aws --endpoint-url $EP s3api get-object --bucket lesson18 --key kms.txt downloaded-kms.txt
cmp kms.txt downloaded-kms.txt
```

A silent comparison confirms identical bytes. If an operation fails, record the S3 error and KMS health before deciding whether the cause lies with permissions, connectivity or the key backend.

## Self-check

- [ ] Distinguish a DEK, key ID and Vault token. Which fields must stay private?
- [ ] Confirm a healthy backend, successful encrypted PUT and matching download.
- [ ] Explain why losing a Transit key has different consequences from removing a bucket default.
- [ ] Use [[S3_SSE_S3_vs_SSE_KMS|the mode comparison]] to decide when to give two objects different key IDs.

## Sources

- [RustFS SSE-KMS backends](https://docs.rustfs.com/en/security-compliance/encryption/kms)
- [RustFS KMS environment variables](https://docs.rustfs.com/en/reference/environment-variables)
- [RustFS SSE-S3](https://docs.rustfs.com/en/security-compliance/encryption/sse-s)

The original course materials record a documentation check on 2026-10-23.
