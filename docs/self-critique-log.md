# Self-Critique Log

## Iteration 10 — Code Review (Post-Task 10)

**Date:** 2026-04-14
**Scope:** Full implementation review of `src/` against `specs/url-shortener.yaml`
**Focus:** Security, validation, redirect safety, spec consistency, error handling, analytics edge cases, duplicate handling

---

### Findings

| ID | Severity | Category | Finding | Requirement |
|---|---|---|---|---|
| CR-001 | **High** | Security | Open redirect — `original_url` not re-validated before issuing 302 redirect. If DB is compromised, service becomes an open redirector. | REQ-SHORT-004 |
| CR-002 | **High** | Security | Rate limiting not implemented — `NFR-SHORT-004` requires 100 req/min/IP on POST /shorten. Exception class exists but no middleware enforces it. | NFR-SHORT-004 |
| CR-003 | **Medium** | Security | Blocklist loaded from disk on every request — performance overhead and potential path traversal if `BLOCKLIST_PATH` is manipulated. | REQ-SHORT-007 |
| CR-004 | **Medium** | Security | No URL length limit — extremely long URLs could cause storage DoS. | REQ-SHORT-006 |
| CR-005 | **Medium** | Input validation | Short code path parameter accepts any string — no regex constraint, causes unnecessary DB queries for invalid patterns. | REQ-SHORT-002 |
| CR-006 | **Medium** | Spec consistency | `is_active` field exposed in API responses but not defined in API contract spec. | REQ-SHORT-001 |
| CR-007 | **Medium** | Spec consistency | `is_active` flag never checked in redirect or duplicate lookup — soft-delete mechanism incomplete. | REQ-SHORT-004 |
| CR-008 | **Medium** | Duplicate handling | Duplicate detection ignores `expires_at` differences — existing mapping returned regardless of new expiry value. | REQ-SHORT-005 |
| CR-009 | **Low** | Route safety | `GET /{short_code}` catch-all route could conflict with future top-level routes — ordering dependency. | REQ-SHORT-004 |
| CR-010 | **Low** | Error handling | Unhandled DB exceptions return raw 500 instead of REQ-SHORT-014 error envelope. | REQ-SHORT-014 |
| CR-011 | **Low** | Analytics | Analytics accessible for expired/deactivated URLs — likely intentional but not documented. | REQ-SHORT-011 |
| CR-012 | **Low** | Duplication | URL format validation duplicated in Pydantic schema and `validation_service` — defense-in-depth, acceptable. | REQ-SHORT-006 |
| CR-013 | **Low** | Security | No HTTPS enforcement — deferred to reverse proxy/deployment configuration. | NFR-SHORT-006 |

---

### Fixes Recommended

**Must fix (High):**

1. **CR-001 — Open redirect defense:** Add a scheme re-check in the redirect handler before issuing 302. Verify `original_url` starts with `http://` or `https://` as a defense-in-depth measure.

2. **CR-002 — Rate limiting:** Implement Task 11 (rate limiting middleware) with in-memory sliding window counter. This is a spec requirement, not optional.

**Should fix (Medium):**

3. **CR-003 — Cache blocklist:** Load blocklist once at startup or use a TTL-based cache. Validate `BLOCKLIST_PATH` is within expected directory.

4. **CR-004 — URL length limit:** Add `max_length=2048` validation to `validate_url()` and/or `ShortenRequest.url` field.

5. **CR-005 — Short code validation:** Add `Path(..., pattern=r'^[a-zA-Z0-9]{6,10}$')` to all endpoints accepting `short_code`.

6. **CR-006/CR-007 — is_active consistency:** Either filter by `is_active=True` in repository queries and add `is_active` to the spec, or remove `is_active` from response schemas until soft-delete is fully designed.

7. **CR-008 — Duplicate expiry handling:** Document in spec that duplicate detection is by URL only (not by URL + expires_at). This is correct idempotent behavior per REQ-SHORT-005.

**Nice to have (Low):**

8. **CR-010 — Catch-all error handler:** Add a generic `Exception` handler in `main.py` that returns `{"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"}}`.

9. **CR-009 — Route order comment:** Add a comment in `main.py` documenting that redirect router must be included last.

---

### Requirement Coverage Summary

| Status | Count | Details |
|---|---|---|
| Fully covered | 13 | REQ-SHORT-001 through 013 |
| Partially covered | 1 | REQ-SHORT-014 (DB errors bypass envelope) |
| Not implemented | 1 | NFR-SHORT-004 (rate limiting) |
| Deferred | 1 | NFR-SHORT-006 (HTTPS — deployment concern) |
| Not tested | 3 | NFR-SHORT-001, 002, 003 (load/perf testing) |

---

## Iteration 11 — High-Priority Fixes Applied

**Date:** 2026-04-14
**Scope:** Fixes for CR-001 through CR-010 from code-review-output.json

---

### Fixes Applied

| CR ID | Severity | Fix | Files Changed |
|---|---|---|---|
| CR-001 | **High** | **Open redirect defense.** Added scheme re-validation (`http://` or `https://`) on `original_url` before issuing 302 redirect. Rejects invalid schemes with `InvalidURLError`. | `src/api/redirect.py` |
| CR-002 | **High** | **Rate limiting implemented.** In-memory sliding window middleware (100 req/min/IP, configurable). Applies to POST /api/v1/shorten, GET /{short_code}, GET /api/v1/analytics/*. Returns HTTP 429 with `Retry-After` header. | `src/middleware/rate_limiter.py`, `src/main.py` |
| CR-003 | **Medium** | **Blocklist cached in memory.** `_load_blocklist()` now caches the parsed set in a module-level variable after first load. Added `reload_blocklist()` for testing/runtime refresh. | `src/services/validation_service.py` |
| CR-004 | **Medium** | **URL length limit.** Added `MAX_URL_LENGTH = 2048` check in both `validate_url()` and `ShortenRequest.url` (Pydantic `Field(max_length=2048)`). | `src/services/validation_service.py`, `src/schemas/url.py` |
| CR-005 | **Medium** | **Short code path validation.** All endpoints accepting `short_code` now use `Path(..., pattern=r'^[a-zA-Z0-9]{6,10}$')`. Invalid patterns rejected before DB query. | `src/api/redirect.py`, `src/api/shorten.py`, `src/api/analytics.py` |
| CR-006 | **Medium** | **is_active removed from API responses.** Field removed from `ShortenResponse` and `AnalyticsResponse` schemas. Not in API contract spec; model column retained for future soft-delete design. | `src/schemas/url.py`, `src/api/shorten.py`, `src/services/analytics_service.py` |
| CR-007 | **Medium** | **Resolved via CR-006.** `is_active` removed from API surface. Model column kept but no longer exposed. Soft-delete enforcement deferred to future iteration when spec is updated. | — |
| CR-009 | **Low** | **Route ordering documented.** Redirect router moved to last position with explicit comment: "MUST be last". Analytics router now registered before redirect. | `src/main.py` |
| CR-010 | **Low** | **Catch-all error handler added.** Unhandled exceptions now return `{"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"}}` with HTTP 500. | `src/main.py` |

### Intentionally Deferred

| CR ID | Severity | Reason |
|---|---|---|
| CR-008 | **Medium** | Duplicate detection ignoring `expires_at` is correct per REQ-SHORT-005: idempotency is by URL, not by URL + expiry. Documented as intentional. |
| CR-011 | **Low** | Analytics accessible for expired URLs is intentional — historical data is valuable. No spec restriction. |
| CR-012 | **Low** | Dual URL validation (Pydantic + service layer) is defense-in-depth. No change needed. |
| CR-013 | **Low** | HTTPS enforcement deferred to deployment layer (reverse proxy/ALB). Not an application concern. |

### Test Results

- **81 tests passed**, 0 failures after all fixes.
- Existing tests verified backward compatibility of schema changes.
- `is_active` test updated to assert field is absent from response.

### Updated Requirement Coverage

| Status | Count | Details |
|---|---|---|
| Fully covered | 14 | REQ-SHORT-001 through 014 (CR-010 closed the gap) |
| Implemented | 1 | NFR-SHORT-004 (rate limiting — CR-002) |
| Deferred | 1 | NFR-SHORT-006 (HTTPS — deployment concern) |
| Not tested | 3 | NFR-SHORT-001, 002, 003 (load/perf testing) |
