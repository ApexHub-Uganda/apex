# Google sign-in and account linking

This guide explains how Google sign-in is connected to the existing Apex Hub authentication system, how to configure it, and how to safely extend it. The authoritative implementation is split across the existing `accounts` app and the existing React auth context; this is not a separate identity or authorization system.

## Design summary

Google proves the identity presented by the browser. Apex Hub then resolves that identity to an explicitly linked `accounts.User` and continues to decide the user’s role, active state, permissions, tenant and allowed actions.

The browser uses Google Identity Services (GIS) **popup authorization-code flow** (`initCodeClient` / `requestCode`). The backend exchanges the single-use code with Google using the server-only OAuth client secret, verifies the returned signed ID token, and then issues the same Apex Hub JWT/session payload as password login. Google access/refresh tokens from the exchange are not persisted or returned to the browser.

This is intentionally different from One Tap ID-token prompt mode: One Tap can decide not to display based on browser/session state and is not a reliable click-triggered chooser. The popup flow gives the user a direct, click-initiated account selection window. See Google’s [authorization code model](https://developers.google.com/identity/oauth2/web/guides/use-code-model?hl=en).

## Request path

```text
Login page or Profile → Security
  → GET /api/v1/auth/google/nonce/ (or /link-nonce/)
  → server returns a random state once; DB stores only its SHA-256 hash
  → GIS initCodeClient({ scope: "openid email profile", state, ux_mode: "popup" })
  → user click calls requestCode(); Google popup returns { code, state }
  → browser POSTs code/state with X-Requested-With: XMLHttpRequest
  → Django validates origin, request marker, intent-bound unexpired single-use state
  → Django exchanges code with Google and verifies the signed ID token claims
  → linked Google subject resolves to existing Apex Hub User
  → existing JWT claim serializer and UserSerializer produce Apex Hub login response
  → AuthContext stores/uses the same authentication state as password login
```

The backend never accepts a frontend-supplied email, role, tenant ID or user ID as identity evidence. `sub` from the signature-verified ID token is the stable provider identity key; the verified email is used for secure linking and the applicant-visible message, not as the sign-in lookup key.

## Source map

| File | Responsibility |
|---|---|
| `backend/apps/accounts/google_auth.py` | Nonce/state issuance, single-use consumption, OAuth code exchange, ID-token verification, account lookup/linking and Apex session issuance. |
| `backend/apps/accounts/models.py` | `GoogleIdentity` and `GoogleAuthNonce`. |
| `backend/apps/accounts/migrations/0006_googleidentity.py` | Identity relationship and uniqueness constraints. |
| `backend/apps/accounts/migrations/0007_googleauthnonce.py` | Shared database-backed, short-lived state challenges. |
| `backend/apps/accounts/urls.py` | Google endpoint registration under `/api/v1/auth/`. |
| `backend/apex_hub/settings.py` | Google client settings and scoped rate limits. |
| `frontend/src/components/auth/GoogleIdentityButton.jsx` | GIS script loading, popup code client, visual control, callback and user-safe errors. |
| `frontend/src/components/auth/GoogleIdentityButton.css` | Transparent, centered Apex-branded text/logo control and focus/hover/pressed states. |
| `frontend/src/services/authService.js` | Nonce requests, code submission, token storage and link/status API calls. |
| `frontend/src/context/AuthContext.jsx` | Integrates Google result into the single existing authentication context. |
| `frontend/src/pages/auth/Login.jsx` | Adds Google as an alternative to the existing username/email + password form and reuses its routing rules. |
| `frontend/src/pages/shared/ProfileWorkspace.jsx` | Shows link status and offers authenticated account linking in Security. |
| `backend/tests/test_google_auth.py` | Google exchange/verifier mocks, identity/linking policy and security behavior tests. |

## Configuration

### Server environment

Set these on the Django server. The secret must only exist in a server-side secret store/environment:

```dotenv
GOOGLE_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-web-client-secret
```

`GOOGLE_CLIENT_SECRET` is required by the current server-side authorization-code exchange. It must never use a `VITE_` prefix or be placed in a frontend environment, JavaScript bundle, template, logs or API response. The repository’s root `.env.example` contains placeholders; the real `.env` is ignored by Git. Do not paste credential values into issue reports or documentation.

### Frontend build environment

Set the public client ID for Vite:

```dotenv
VITE_GOOGLE_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
```

The browser requires the public ID to initialize GIS; it is not a secret. `frontend/.env.example` documents the variable. Client ID values in frontend and backend must refer to the same Google web application client.

### Google Cloud Console

For popup mode, authorize every exact frontend origin under **Authorized JavaScript origins**. Origins include scheme, host and optional port, and must match how the browser opens Apex Hub. Examples for this project are `http://localhost:3000` for the Vite local server and the deployed HTTPS frontend origin(s). Keep the active ngrok origin if the tunnel is still in use. `https://localhost:3000` does not authorize `http://localhost:3000`.

The current popup code client does not navigate the browser to an application callback route. The callback is a JavaScript handler; code is posted to the existing `/api/v1/auth/google/` or `/api/v1/auth/google/link/` endpoint. However, when Django exchanges that code, it sends the calling **origin** as `redirect_uri`. Register that exact origin (for example, `http://localhost:3000`) under **Authorized redirect URIs** as well. A callback path such as `http://localhost:3000/api/v1/google/callback/` is a different URI and does not match the code flow’s origin. Do not add a fake callback route to the frontend. Keep existing path-based redirect URIs only if another flow/product uses them.

The server accepts a code exchange only when the request `Origin` matches `CORS_ALLOWED_ORIGINS` or the configured `PUBLIC_APP_URL`, and requires the `X-Requested-With: XMLHttpRequest` marker. Production configuration must therefore include the real frontend origin in the deployed CORS/public-app settings as appropriate. Authorized JavaScript origin, authorized redirect URI, and Django origin configuration are all required for the code exchange; one does not replace the others.

### Install / deploy

`backend/requirements.txt` declares `google-auth[requests]`; it supplies Google’s maintained ID-token verification and HTTP transport. Install the backend requirements using the normal deployment process, apply the accounts migrations, restart/redeploy Django with the server credentials, and rebuild/redeploy the frontend with its public client ID. Do not apply migrations manually in production without the normal release/backup process.

## Endpoints

Paths are relative to `/api/v1/auth/`:

| Method + path | Access | Purpose |
|---|---|---|
| GET `google/nonce/` | Public, rate-limited | Return a short-lived sign-in state. Requires both client ID and secret to be configured. |
| POST `google/` | Public, rate-limited | Accept `{code, state}` plus required `X-Requested-With`; exchange/verify and sign in only a linked Apex Hub user. |
| GET `google/link-nonce/` | Apex Hub authenticated, tenant active, rate-limited | Return state bound to link intent. |
| POST `google/link/` | Apex Hub authenticated, tenant active, rate-limited | Exchange/verify code and link the Google subject to the current user under same-email rules. |
| GET `google/status/` | Apex Hub authenticated | Return whether the current Apex Hub account has a linked Google identity and the stored linking email. |

Sign-in, link and nonce paths have separate DRF throttle scopes configured in `settings.py`. The code/state request is not a JWT authentication response until backend exchange, signature verification and account policy checks all succeed.

## Identity and account policy

### Database model

`GoogleIdentity` has a foreign key to the existing Apex Hub `User`, provider name, provider subject (`sub`), email captured at link time and timestamps. Constraints prevent one provider subject from belonging to multiple users and prevent a user from linking multiple identities for the same provider. The schema intentionally does not add Google profile/role/tenant copies to `User`.

`GoogleAuthNonce` stores a SHA-256 hash of a random high-entropy state, its purpose (`signin` or `link`), expiry, consumed time and creation time. It is database-backed so it works across multiple app workers; it is not dependent on a process-local cache. A state can be consumed once and only for its intended action.

### Sign-in

- A linked Google `sub` authenticates the linked active Apex Hub user.
- An email match alone never links an existing account. If the subject is not linked, the API returns a generic instruction to use the current login method and link Google from Profile → Security.
- An unknown Google user is not auto-created. School invitation, tenant membership, staff onboarding and role assignment continue to be managed by existing Apex Hub workflows.
- Inactive/suspended user policy remains enforced; no provider login creates or changes a role or tenant association.
- Apex Hub’s normal token serializer provides claims and the current user serializer provides the frontend user object. The browser’s normal remember-me/token persistence and role redirect paths are reused.

### Linking

Linking requires a currently authenticated Apex Hub account, active tenant permission, an unexpired link-intent state, a verified Google ID token, and exact normalized equality between the Google email and the Apex Hub user’s email. A Google subject already owned by another user is rejected. A different Google subject cannot replace an existing link through this endpoint; support/admin procedures would be needed to change it.

This authenticated same-email action proves the caller controls the Apex Hub session and the Google account. Never change this to blind auto-linking on matching email. Never allow a Google callback to select a role, school or tenant.

## Verification performed by the backend

`exchange_google_auth_code` performs the following before granting Apex Hub access:

1. Requires configured server client ID and client secret.
2. Requires bounded code/state payloads, exact request marker, allowed browser origin and a valid unconsumed intent-bound state.
3. Exchanges the one-time authorization code with Google’s token endpoint using the client ID/secret and the calling frontend origin as the popup redirect URI.
4. Verifies the returned ID token signature and audience using `google-auth` and Google’s signing keys.
5. Checks issuer, audience, subject, email shape and `email_verified`; expiration/signature checks are performed by the verification library.
6. Uses only verified claims for subject/email resolution. It does not trust unverified client profile fields.

Access and refresh tokens returned by the token endpoint are not retained. No Gmail, Drive, Calendar or other Google API scopes are requested; requested sign-in scopes are only `openid email profile`.

The code exchange request is logged without raw code, token or secret. Verification failures return a user-safe message; server logs should contain diagnostic types/statuses only. Do not add request-body logging or token dumps.

## Error handling and common setup failures

| Symptom | Likely cause / action |
|---|---|
| Google popup says `origin_mismatch` | Add the exact browser origin under Google Cloud **Authorized JavaScript origins**. `http` vs `https`, hostname and port must match exactly. |
| Button says Google is not configured | Check backend `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, frontend `VITE_GOOGLE_CLIENT_ID`, process restart and frontend rebuild. Do not expose the secret while diagnosing. |
| Popup is blocked | Allow pop-ups for the Apex Hub origin and retry. The component uses a direct click handler to `requestCode()` so the popup is opened within the user gesture. |
| Account selection completes, then identity verification fails | The API reports safe categories for client/audience mismatch, issuer mismatch, expired/early token or server clock issues, signature/format verification, and Google verification-service connectivity. It does not log or return tokens, claims, secrets, or raw provider exception text. Verification allows at most 120 seconds of clock skew while retaining signature, issuer, audience, and expiry checks. A reported `audience_mismatch` means compare the frontend and backend Web client IDs; `token_time_invalid` means check the backend system clock; `token_signature_or_format_invalid` means check backend access to Google's signing certificates and retry. Restart the backend after changing code or environment, and rebuild/restart the frontend after changing its client ID. |
| Code/state expired or invalid | State has a short lifetime and is single-use. Refresh the page or retry; the component obtains a new state after completed callbacks. Do not reuse an authorization code. |
| Code exchange rejected by origin | Ensure browser origin is included in Django `CORS_ALLOWED_ORIGINS` or equals `PUBLIC_APP_URL`, as well as Google’s authorized JS origins. |
| Account not linked | Sign in with the existing Apex Hub method and link under Profile → Security. Matching email alone does not auto-link. |
| `X-Requested-With` / preflight rejection | Keep the explicit Axios header and ensure the active CORS middleware allows the standard `X-Requested-With` header. |

Never “fix” a setup failure by disabling signature/audience checks, accepting a browser-provided email, loosening account matching, allowing `*` origins, or bypassing the user’s active state.

## Extending safely

### Adding another identity provider

Before generalizing this feature, confirm there is a product need for multiple providers. If so, extract provider-neutral identity/state abstractions carefully, retain `(provider, provider_subject)` uniqueness, keep provider secrets server-side, and preserve the existing `User` and authorization model. Do not make an `AuthProvider` context or second user store.

### Changing account-link policy

Change `GoogleLinkView` and `GoogleIdentity` constraints together, document migration/backfill behavior, and add tests for cross-user subject ownership, case/whitespace normalization, inactive users, conflict races and replacement/unlink policy. Do not make email equality the sign-in lookup key.

### Changing authentication response or redirect behavior

Keep response compatibility with `CustomTokenObtainPairSerializer`, `UserSerializer`, `AuthContext` and existing post-login route logic. Reuse `authService` token-storage helpers. Do not add a second token key or global auth provider.

### Changing scopes or Google API access

Basic authentication does not need Google API access tokens. Requesting additional scopes requires a separate product/security justification, updated consent and privacy disclosure, new token lifecycle decisions, and tests. Do not store code-exchange access or refresh tokens for sign-in alone.

## Tests and release checklist

Backend tests are in `backend/tests/test_google_auth.py`; Google’s remote verifier/token endpoint is mocked so tests do not require a live login. The suite exercises linked sign-in, account-link policy, unlinked/new user rejection, invalid claims, code/state replay and policy behavior. Existing password auth regressions remain in `backend/tests/test_auth.py`.

For a change to this area, run focused tests (`python -m pytest tests/test_google_auth.py tests/test_auth.py` from `backend`), Django system checks, relevant migration checks and the frontend build/lint process. Before release, verify in a browser using each intended production/local origin, confirm the popup opens, the resulting Apex Hub role/tenant is correct, and password login/refresh/logout still work. Never use live production credentials in automated tests.

Operational release checklist:

- [ ] Same web OAuth client ID configured in Django and Vite.
- [ ] Client secret available only to Django through a deployment secret/environment variable.
- [ ] Authorized JavaScript origins match every exact browser origin.
- [ ] Django CORS/public app origin configuration matches the deployed browser origin.
- [ ] Accounts migrations `0006_googleidentity` and `0007_googleauthnonce` are applied.
- [ ] `google-auth[requests]` is installed in the backend environment.
- [ ] Frontend rebuilt after setting `VITE_GOOGLE_CLIENT_ID`.
- [ ] Password sign-in, role routing, tenant boundaries, link/unlink conflict handling and inactive-account rejection verified.
- [ ] Logs and error reporting do not capture OAuth codes, ID tokens or client secrets.
