---
title: "S3 KMS and Envelope Encryption"
aliases:
  - "Envelope Encryption"
  - "Data Encryption Keys and Key Encryption Keys"
  - "S3: урок 16А"
tags:
  - s3
  - rustfs
  - security
  - kms
  - encryption
  - envelope-encryption
  - course
---

# S3 KMS and Envelope Encryption

**Envelope encryption** uses one key to encrypt an object and another to protect the first key. For `photo.jpg`, RustFS can store the encrypted photo alongside its encrypted data key while a key management service (KMS) controls the key needed to recover it.

## Why encrypt the key?

Encryption transforms plaintext into ciphertext using an algorithm and a secret key. Decryption recovers the original bytes. The Advanced Encryption Standard (AES) is public. AES-256 uses a secret of 256 bits (32 bytes), and a mode specifies how the algorithm is applied. Anyone with the ciphertext and a usable plaintext key can recover the photo.

| Key | What it protects | Example |
| --- | --- | --- |
| Data encryption key (DEK) | Bytes of an individual object | `DEK-1` encrypts `photo.jpg` |
| Key encryption key (KEK), also called a master key | The data key | `KEK-A` wraps `DEK-1` |

```text
photo.jpg + DEK-1  → encrypted photo
DEK-1     + KEK-A  → wrapped DEK-1
report.pdf + DEK-2 → encrypted report
DEK-2      + KEK-A → wrapped DEK-2
```

A new object can use a fresh DEK while the same KEK protects many DEKs. The encrypted data key is called a **wrapped DEK**. It can travel with the ciphertext because using it requires access to the appropriate KEK.

> [!abstract] Where the chain ends
> Another key could protect the KEK, but ultimately a root key or protected secret needs physical safeguards, access control and reliable infrastructure.

## Write an object

This diagram shows the logical steps of `PutObject` in the KMS-backed RustFS model. Exact backend operations differ.

```mermaid
flowchart TD
    A[Client sends plaintext] --> B[RustFS obtains a fresh DEK]
    B --> C[Encrypt object with DEK]
    B --> D[Wrap DEK using KEK]
    C --> E[(Encrypted object bytes)]
    D --> F[(Wrapped DEK and metadata)]
```

The encrypting process needs the plaintext DEK during the operation. Storing that plaintext key as ordinary object metadata would defeat the separation. The selected backend controls the KEK.

## Read the same object

1. RustFS checks the caller's [[S3_Access_Control|S3 permissions]].
2. It finds the encrypted bytes and wrapped DEK for the requested object or version.
3. It uses the appropriate KMS key to unwrap the DEK.
4. RustFS decrypts the photo and returns its original bytes. [[S3_TLS|HTTPS]] protects them in transit.

For SSE-S3 and SSE-KMS the client needs neither key. A caller with valid read access can receive plaintext, so storage encryption still depends on authentication and policy enforcement.

## Distinguish key material from credentials

A KMS manages key creation or registration, permitted operations, rotation and retirement.

- The **key ID** such as `rustfs-default-key` names a key. It can appear in metadata.
- The **KEK material** consists of secret bytes. Losing the required material can make dependent objects unreadable.
- A **KMS token** authenticates RustFS to the key service. A leaked token can allow someone to use keys within its permissions.

Rotation creates a new key version for future operations. Existing objects may still depend on prior versions. Preserve the ability to unwrap every DEK in live data and backups until those dependencies have been removed.

## Compare RustFS backends

The documented RustFS implementation uses KMS for both [[S3_SSE_S3|SSE-S3]] and [[S3_SSE_KMS|SSE-KMS]]. They differ in [[S3_SSE_S3_vs_SSE_KMS|how the key is selected]].

| Backend | Where the KEK is used |
| --- | --- |
| Local | The RustFS host stores key material. Protect and back it up separately. |
| Vault KV v2 | RustFS retrieves a secret from Vault and performs wrapping locally. |
| Vault Transit | Vault performs cryptographic operations without exporting the Transit key material to RustFS. |

Vault runs separately from S3. The request value `aws:kms` selects an S3 API mode and says nothing about whether the backend is AWS KMS.

## Inspect Console without changing settings

Open the [[RustFS_Local_Deployment|lab Console]] at `http://127.0.0.1:9001` and select **Server-Side Encryption (SSE) Configuration**. No running Vault instance is required for this inspection.

1. Record **Backend Type**, **Status**, **Health** and **Default SSE Key** in **KMS Status Overview**. A status of `NOT CONFIGURED` means the backend still needs setup.
2. Compare the **KMS Backend** options with the table. Choosing a backend alone cannot create a key.
3. Find **Default SSE Key**. Explain why this field needs an existing key ID rather than a password.
4. Locate **Vault Server Address**, **Vault Token** and **Transit Mount Path**. Distinguish the token from the KEK and its ID.
5. Look for KMS cache controls in **Advanced Settings**. Consider how cached material might change observations during a brief outage. Leave the configuration unchanged.

## Self-check

- [ ] Which key encrypts the photo, and which key protects that key?
- [ ] Why can a wrapped DEK accompany the object while a plaintext DEK cannot?
- [ ] Which old key versions must remain available when restoring a bucket after rotation?

## Sources

- [RustFS KMS backends](https://docs.rustfs.com/en/security-compliance/encryption/kms)
- [RustFS SSE-S3 data keys](https://docs.rustfs.com/en/security-compliance/encryption/sse-s)
- [AWS KMS envelope encryption](https://docs.aws.amazon.com/kms/latest/developerguide/kms-cryptography.html)
- [HashiCorp Vault Transit secrets engine](https://developer.hashicorp.com/vault/docs/secrets/transit)

The original course materials record a documentation check on 2026-10-23.
