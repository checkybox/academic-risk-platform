# ADR-005: Server-Side Opaque Session Authentication via HttpOnly Cookies

**Status:** Accepted & Verified in Week 4 PoC  
**Date:** 25 December 2026  
**Authors:** Vitaliy Golubenko (lead), reviewed with Aruzhan Kartam & Saniya Yerzhan  
**Linked Requirements:** `FR-007`, `NFR-001`, `NFR-002`, `NFR-006`, `SEC-04`, `SC-05`

---

## 1. Context & Design Issue

PA1 deferred authentication and session design to PA2. Because Academic Risk Platform stores private student workload observations (and potentially future burnout outcomes), we must choose a concrete authentication and session architecture that:
1. Prevents cross-site scripting (XSS) token exfiltration from browser JavaScript (`localStorage`/`sessionStorage`),
2. Supports immediate server-side revocation on sign-out (`REQ-V12` / `SC-05`),
3. Prevents accidental cross-account cache reuse on shared campus computers, and
4. Fits a three-student, 150-hour modular monolith without external paid identity providers.

## 2. Feasible Alternatives Considered

| Criterion | Option A: Server-side opaque sessions in `HttpOnly; SameSite=Lax` cookies *(Selected)* | Option B: Stateless JWT Bearer tokens in `localStorage` | Option C: External OAuth2 / University SSO (OIDC) |
| --- | --- | --- | --- |
| **XSS token theft resistance** | High — JavaScript cannot read `HttpOnly` cookies. | Low — any XSS payload can exfiltrate `localStorage` tokens. | High if paired with BFF cookies, low if SPA stores tokens. |
| **Immediate sign-out revocation** | Native — `UPDATE sessions SET revoked_at = now()` invalidates immediately. | Weak — stateless JWTs remain valid until expiry unless a server deny-list is built (re-inventing sessions). | Depends on IdP logout federation. |
| **CSRF protection** | `SameSite=Lax` + JSON `Content-Type` + CORS allow-list. | Immune to cookie CSRF, vulnerable to XSS. | Standard OAuth `state`/PKCE. |
| **Operational / 10-week feasibility** | High — 1 PostgreSQL table (`sessions`) + Argon2id + ~80 lines of Python. | High — minimal DB lookups. | Blocked — requires AITU IT institutional IdP registration outside course scope. |
| **Privacy / At-rest hygiene** | Only SHA-256 hash of 256-bit CSPRNG token stored in DB; raw token never logged. | Signing key compromise mints arbitrary user tokens. | External IdP logs student access metadata. |

## 3. Decision

We adopt **Option A**:
- **Password storage:** Argon2id (`argon2-cffi`, `time_cost=2`, `memory_cost=65536`, `parallelism=1`), minimum password length 10 characters.
- **Session issuance:** On `POST /api/v1/auth/login`, generate a 256-bit CSPRNG token (`secrets.token_urlsafe(32)`), store **only** its SHA-256 digest in `sessions` via narrow `SECURITY DEFINER` function `auth_create_session(...)`, and return the raw token exclusively in a `Set-Cookie` header with `HttpOnly`, `SameSite=Lax`, `Path=/` (and `Secure=true` under HTTPS deployment).
- **Session validation & revocation:** Every private route resolves the hashed cookie via `auth_resolve_session(...)`, enforces `Cache-Control: no-store`, and `POST /api/v1/auth/logout` revokes the DB session (`revoked_at = now()`), clears the cookie, and resets React client state.

## 4. Trade-Offs & Consequences

- **Positive:** Immediate revocation verified by `REQ-V12` (replaying a logged-out cookie fails with HTTP `401`); zero JavaScript access to session secrets; zero external vendor cost or institutional blocker; narrow `SECURITY DEFINER` DB functions prevent `arp_app` from enumerating the `accounts` or `sessions` tables.
- **Negative / Trade-offs:** Adds one indexed primary-key lookup per authenticated API request (~<1 ms on local PostgreSQL); requires `credentials: "include"` on browser `fetch()` calls and explicit CORS `allow_origins` (no wildcard `*`); local HTTP development sets `ARP_COOKIE_SECURE=false` and must flip to `true` behind HTTPS in deployment.
- **Future extension:** If AITU university SSO is approved after graduation, an OIDC callback can mint the exact same internal `sessions` record without changing downstream RLS or API routes.
