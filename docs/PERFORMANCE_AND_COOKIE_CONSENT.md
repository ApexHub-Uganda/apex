# Apex Hub performance and browser storage

**Status:** Implemented incrementally; production performance and cookie inventory still require deployment measurement.  
**Reviewed:** 17 December 2026

## What the repository uses

- The browser client is a Vite-built React SPA. Vite fingerprints emitted production assets; React Query (`@tanstack/react-query`) is the shared in-memory query cache. No query-cache persistence plugin or service worker was found.
- The frontend Nginx configuration enables gzip. It now gives long immutable caching only to hash-shaped files under `/assets/`, short revalidation to unversioned public files, and revalidation to the SPA HTML shell.
- Django serves static files through WhiteNoise `CompressedManifestStaticFilesStorage`. `USE_REDIS_CACHE=1` selects the shared Django Redis cache in development and production; pytest always uses isolated local memory. The checked-in Compose stack enables Redis caching by default and starts Celery worker/beat services. Native local development can use either `USE_REDIS_CACHE=0` for in-process memory or `USE_REDIS_CACHE=1` with Redis available at `REDIS_URL`.
- Existing server caches include subscription/tenant flags, navigation/modules, dashboard widgets, role permissions, and currency rates. Tenant-owned entries are keyed with tenant IDs, use short TTLs, and are invalidated by their owner services. Cache keys also receive an environment prefix and key version so development and production namespaces do not collide when sharing a Redis service. Cache backends are not persisted to browser storage.
- Expensive finance, HR, library, hostel, attendance, and revenue report endpoints retain their existing authorization and additionally share a tenant-wide request budget (`TENANT_REPORT_RATE`, default `20/minute`). DRF per-user and anonymous throttles remain enabled. Redis makes these limits shared across app workers; local-memory mode is process-local and intended for single-process development/testing.
- No service worker, analytics tag, advertising pixel, or browser query-cache persister was found. The Google Identity Services client is loaded for the user-selected Google sign-in flow.

## Changes made

### Static assets and API responses

- Vite output with content fingerprints receives `public, max-age=31536000, immutable`; unversioned public files receive a one-day revalidation window. SPA HTML uses `no-cache, must-revalidate`, so it discovers each deployment's new hashed filenames without forcing users to clear site data.
- The landing hero now serves responsive WebP sources at 960 px (61.95 kB) or 1600 px (133.37 kB), with the original 1920 px JPEG retained as the compatibility fallback (390.63 kB). This lets modern browsers select a smaller suitable image while keeping an existing-format fallback.
- Nginx's `/api/` route is explicitly selected before file-extension locations and applies `private, no-store, no-cache, max-age=0, must-revalidate`. Django's `NoStoreApiResponsesMiddleware` provides the same policy when traffic reaches Django directly or through the development proxy.
- API responses are deliberately not browser-cached, including public discovery responses. This conservative boundary prevents accidental caching of user, student, financial, role, authentication, and tenant payloads. Backend authorization remains required for every request.
- The policy separates `/assets/` generated hashed build output from unversioned branding assets in that same directory; only names matching the generated fingerprint pattern receive immutable caching.

### Frontend loading and query reuse

- Route page imports in `frontend/src/App.jsx` are lazy-loaded under a shared `ApexLoader` suspense fallback. Existing route structure and authorization wrappers remain in place.
- React Query retains cached data in memory for five minutes and uses the existing 30-second default stale window. Tenant context keeps a 30-second stale window, refreshes on focus, and relies on explicit invalidation after permission/settings mutations instead of polling every 30 seconds and refetching on every mount.
- Landing trusted-school and case-study sections share one query key and data request, cached for five minutes. This avoids duplicate requests for the same public school list.
- Query memory is cleared on logout/session expiry, sign-in, active-role change, and a cross-tab local-storage access-token change. This prevents private data cached for one identity or role from being displayed after an account transition.

### Cookie and storage preferences

- The previous landing notice merely stored a dismissal flag. It has been replaced with a global choice interface: Accept all, Reject optional, Customize/Save, and a persistent Privacy settings control.
- Essential authentication/session storage is always active. Optional functional preferences and the non-personal currency-rate fallback cache (theme, display currency, map basemap, reference rates) default to off, are read/written only after the user opts in, and are removed when optional preferences are rejected or withdrawn.
- The browser stores a minimal choice record containing policy version, category selection, and decision time. It contains no account identifier and is not sent to the server. A policy-version change clears old optional preference keys and presents the updated choice interface again.
- No analytics or marketing category is activated because no corresponding frontend technology was found. Google sign-in is a user-initiated authentication flow, not an analytics integration.
- Preferences can be reopened from the application or via `/privacy_policy/cookies-policy.html` → **Open Apex Hub privacy settings**. The cookie policy documents the observed storage and distinguishes cookies, local/session storage, and HTTP caching.

## Why there is no service worker or persistent API cache

The SPA contains authenticated, tenant-specific learner, financial, examination, attendance, and document data. A service worker would add a second cache lifecycle and update/invalidation path without a demonstrated offline requirement. Fingerprinted static assets already receive persistent browser HTTP caching, while all API responses remain no-store. React Query provides short-lived in-memory reuse and explicit invalidation without persisting sensitive data across sessions. Revisit a service worker only with measured repeat-visit/offline requirements and a security review of every request class.

## Baseline and verification limits

The production build before route splitting reported a 1,508.36 kB main JavaScript chunk (396.58 kB gzip). After splitting page and layout routes, the main entry chunk is 552.90 kB (155.28 kB gzip): a 63.3% reduction in raw entry-chunk size and 60.8% in gzip size. These are the entry chunk only; navigation now downloads route chunks on demand, so they do not represent total bytes for a complete session. The build still reports the entry chunk above its 500 kB warning threshold. These are build-artifact measurements, not Core Web Vitals or user-perceived timings.

No production browser session or reachable PostgreSQL server was available to measure LCP, INP, CLS, TTFB, API/database timings, cache-hit ratios, or repeat-navigation request counts. The configured PostgreSQL connection to localhost:5432 timed out during migration checks. Those results must be collected against a deployed staging environment before claiming real-world speedup. The post-split entry chunk still exceeds Vite's 500 kB warning threshold at 552.82 kB raw (155.25 kB gzip). Existing cache hit/miss telemetry was not found and has not been added because the production cache backend is optional and not available for measurement here.

## Operations and maintenance

1. Build and deploy the frontend together with the applicable Nginx SPA config. Keep the HTML shell revalidating and preserve fingerprinted filenames from the Vite build output.
2. Deploy Django with the new middleware. Confirm API responses include the no-store policy through both direct backend and Nginx/Vite proxy paths.
3. Set `REDIS_URL`, `CELERY_BROKER_URL`, `USE_REDIS_CACHE`, `CACHE_KEY_PREFIX`, and (if desired) `TENANT_REPORT_RATE` per environment. The Compose defaults enable Redis caching and one Celery worker plus one beat scheduler. Run only one beat scheduler per environment.
4. Test account/role changes in multiple tabs, tenant switches, consent rejection/withdrawal, and new frontend deployment URLs.
5. Before policy approval, inspect real production `Set-Cookie` headers and browser storage with Google sign-in, normal login, logout, password reset, and the school's deployed hosting/CDN configuration.

## Known follow-up work

- Capture production Core Web Vitals and API/database profiles before adding server-side caching to dashboard aggregates or tenant-specific API data. Avoid adding TTL caches without a proven invalidation event.
- The current report budget limits request frequency but reports still execute synchronously. Before workloads grow, move the heaviest exports to tenant-scoped asynchronous jobs with queue fairness, bounded concurrency, cancellation, and per-tenant queue/latency metrics. Celery health currently is not probed by the public health endpoint.
- Cache hit/miss and per-tenant resource telemetry still needs a production-grade metrics destination; do not treat the health endpoint or per-tenant throttle as resource monitoring.
- Run a browser-level consent test in a deployment that can inspect network requests and browser cookies. The current application has no optional analytics/marketing integration to block.
- Consider further chunking only from bundle-analysis evidence; the route boundaries provide a safer first split without introducing dependencies.
- The on-device consent record is not a server audit ledger. If Apex Hub requires durable evidence tied to an account or legal basis, design that separately with data-protection review.
