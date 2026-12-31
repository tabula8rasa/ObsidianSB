---
title: Single Sign-On (SSO)
aliases:
  - SSO
  - Single Sign-On
tags:
  - sso
  - authentication
  - security
  - architecture
---

# Single Sign-On (SSO)

**Single sign-on (SSO)** lets you sign in once and open several applications that trust the same **identity provider (IdP)**. Opening Google Drive after signing in to Gmail illustrates the experience.

A password manager fills in separate credentials for each site. With SSO, each application accepts proof of identity from the provider.

## One sign-in, separate sessions

Consider two web applications, Mail and Calendar, using the OpenID Connect authorization code flow.

1. **Open Mail.** Mail has no local session for you, so it redirects your browser to the IdP.
2. **Sign in at the IdP.** The provider verifies your identity and establishes a session using a secure browser cookie. Mail never receives your password.
3. **Return to Mail.** Mail exchanges an authorization code for tokens. It checks the ID token's signature, issuer, audience, and expiration before creating its own local session.
4. **Open Calendar.** Calendar redirects you to the same IdP. The provider recognizes its session and can issue a new code without prompting you again. Calendar obtains its own ID token and creates a separate session.

**Why can signing out appear to have no effect?** Signing out of Mail may leave both Calendar and the IdP signed in. If you reopen Mail, the active IdP session can sign you straight back in.

## What each protocol does

| Protocol | Role |
| --- | --- |
| OpenID Connect (OIDC) | Adds authentication to OAuth 2.0 for web and mobile apps. The app is the *relying party*. |
| OAuth 2.0 | Delegates access to resources. An access token alone does not establish the user's identity for sign-in. |
| SAML 2.0 | Security Assertion Markup Language carries signed identity assertions to a *service provider*, often an enterprise web app. |
| Kerberos | Uses tickets for authentication within a network, including Windows domains. |

## Benefits and risks

Centralizing sign-in lets administrators enforce multifactor authentication and disable accounts in one place. Applications can avoid storing passwords. **Authorization** remains a separate decision. Signing in establishes who you are. Each application decides what you can do.

An IdP outage can block new sign-ins across many applications while existing sessions continue. A compromised account can expose several services, and a stolen session cookie can grant access until the session expires or is revoked.

Protect sessions with HTTPS and `Secure`, `HttpOnly` cookies. Limit token lifetimes, log sign-ins, and require fresh authentication for sensitive actions.

## Sources

- [OpenID Connect Core — Authorization Code Flow](https://openid.net/specs/openid-connect-core-1_0.html#CodeFlowAuth)
- [NIST — Session Management](https://pages.nist.gov/800-63-4/sp800-63b/session/)
- [OWASP — Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
