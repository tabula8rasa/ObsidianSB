---
title: "How Digital Signatures Work"
aliases:
  - "Digital Signatures"
  - "Digital Signature Verification"
tags:
  - security
  - cryptography
---

# How Digital Signatures Work

A **digital signature** lets a recipient verify that the signed data is intact and that the signature was created with the private key corresponding to a given public key. Identifying the signer also requires a trusted link between that public key and a person or organization.

Suppose Alice signs a file containing `Contract #15`. If Bob receives `Contract #16` with the original signature, verification fails.

## Key components

| Component | Role |
| --- | --- |
| Document | The exact bytes Alice signs |
| Hash function | Produces a fixed-length digest of the data |
| Private key | Alice keeps it secret and uses it to sign |
| Public key | Bob uses it to verify the signature |
| Certificate | Binds a public key to an identity that Bob can check |

## 1. Signing the document

1. Alice selects the file containing `Contract #15`.
2. Her signing software hashes the file. In this example, it uses SHA-256, which produces a 256-bit digest.
3. The software uses Alice’s private key to create an RSA-PSS signature for the document.
4. Alice sends the file and a separate signature file to Bob. She can include her certificate. Some formats also support embedded signatures.

RSA-PSS, ECDSA, and EdDSA each define their own signing and verification operations. Describing signing as “encrypting the hash” is misleading.

**Signing leaves the contents readable.** If the contract is confidential, Alice also needs encryption.

## 2. Verifying the signature

1. Bob obtains Alice’s public key from a trusted source. If Alice supplied a certificate, Bob validates its chain and checks that it identifies Alice.
2. Bob’s software hashes the received file with SHA-256.
3. It checks the signature against that digest using Alice’s public key and the same RSA-PSS parameters.

| File Bob checks | Signature | Result with Alice’s public key |
| --- | --- | --- |
| `Contract #15` | Original | Valid |
| `Contract #16` | Original | Invalid |
| `Contract #15` | Damaged | Invalid |

A failed check alone cannot tell Bob what went wrong. Using the wrong public key can produce the same result as changing the document.

## Overview

```text
Alice   Document + private key              → Signature
Bob     Document + signature + public key   → Valid or invalid
```
