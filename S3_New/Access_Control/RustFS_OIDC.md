---
title: "RustFS OpenID Connect"
aliases:
  - "RustFS OIDC"
  - "RustFS Single Sign-On"
  - "S3: урок 21"
tags:
  - s3
  - rustfs
  - security
  - oidc
  - sso
  - iam
  - course
---

# RustFS OpenID Connect

**OpenID Connect (OIDC)** adds authentication to OAuth 2.0. A user can sign in through an external identity provider (IdP) such as Keycloak while [[RustFS_IAM|RustFS policies]] determine which buckets they can access.

## Authorization code flow

The provider authenticates the user and returns a short-lived code. Proof Key for Code Exchange (PKCE) binds the exchange to the client that initiated it.

```mermaid
sequenceDiagram
    participant B as Browser
    participant R as RustFS Console
    participant I as OIDC provider
    B->>R: Start OIDC login
    R-->>B: Redirect with PKCE challenge
    B->>I: Authenticate user
    I-->>B: Redirect with authorization code
    B->>R: Callback with code and state
    R->>I: Exchange code for tokens
    I-->>R: ID token
    R-->>B: RustFS session with temporary credentials
```

RustFS verifies the ID token signature with the provider's JSON Web Key Set (JWKS) and checks issuer, audience, validity and nonce. The ID token is a JSON Web Token (JWT) identifying the user. Group or role claims can map to local policy names. The resulting Security Token Service (STS) session has its own access key, secret and session token for S3 requests.

## Read the OIDC Providers form

| Field | What to enter or check |
| --- | --- |
| Provider ID | Stable identifier used in the callback path |
| Enabled | Whether this integration is active |
| Display Name | Label on the sign-in screen |
| Configuration URL | Discovery document listing authorization, token and JWKS endpoints |
| Client ID | RustFS application's registration at the provider |
| Client Secret | Application secret issued by the IdP, distinct from user passwords and S3 secrets |
| Scopes | Include `openid`. Add `profile` and `email` if needed. |
| Other Audiences | Additional accepted token `aud` values only if required |
| Use Dynamic Redirect URI | Derive the callback dynamically from the deployment |
| Redirect URI | Fixed address to return the browser to after login |
| Advanced Settings | Claim Name, Groups Claim and Roles Claim mappings |

**Environment Managed** entries are read-only in the referenced Console. Update their environment variables and restart RustFS. **Validate** checks the form. **Save** persists the provider. Follow the restart notice for your version.

## Register the callback

Use a fixed callback for the lab. Replace the hostname with the public [[S3_TLS|HTTPS]] address of your deployment.

```text
https://rustfs.example.com/rustfs/admin/v3/oidc/callback/<provider-id>
```

For `Provider ID = default`, the last segment is `/default`. Register the exact same URL at the provider. Dynamic redirects require a correctly configured public reverse proxy address and a matching IdP allowlist.

## Inspect the form without an IdP

1. Open **OIDC Providers**. A fresh setup may display `No OIDC providers configured yet`.
2. Open **Add Provider**, leave `openid,profile,email` and try **Validate** without Configuration URL or Client ID.
3. Record required fields. Find the claim mappings under **Advanced Settings**. Close the form without saving fictitious values.

## Test sign-in with Keycloak

The form requires a real provider, users and claims for an end-to-end test. Keep a separate administrative session available.

1. Register a confidential client in Keycloak. Enable authorization code flow with PKCE S256 and register the fixed callback.
2. In **Add Provider**, enter the provider ID, display name, discovery URL, client ID and secret, scopes and redirect URI. Enable the provider.
3. If Keycloak emits a flat `groups` array, set **Groups Claim** to `groups`. Map only intended values to exact RustFS policy names such as `readonly`.
4. Validate, save and restart the lab server as directed. Open OIDC login in a private window.
5. Confirm the provider accepts the user, the callback returns to Console and an allowed read succeeds while an ungranted operation fails.

## Diagnose failures

| Symptom | Check |
| --- | --- |
| Callback error | Exact URI, provider ID, HTTPS and external proxy address |
| Unreachable provider | Discovery URL and certificate trust from inside the RustFS container |
| Successful login without access | Group or role claim values and local policy names |
| Stale configuration | Restart and environment-managed overrides |
| Audience or issuer error | Token `aud`, `iss`, client ID and provider configuration |

## Self-check

- [ ] Distinguish the ID token from the STS session token.
- [ ] Explain each form field and construct the full callback for provider `lab`.
- [ ] Explain why Keycloak can authenticate a user who lacks bucket access.

## Sources

- [RustFS OpenID Connect](https://docs.rustfs.com/en/security-compliance/oidc)
- [RustFS Keycloak configuration](https://docs.rustfs.com/en/security-compliance/oidc/keycloak)
- [RustFS IAM](https://docs.rustfs.com/en/security-compliance/iam)

The original course materials record a documentation check on 2026-10-23.
