\# Traceability Matrix



| Requirement ID | Requirement Summary | Code File(s) | Test File(s) | Status |

|---|---|---|---|---|

| REQ-SHORT-001 | Shorten valid URL | src/services/url\_service.py, src/api/shorten.py, src/schemas/url.py | tests/test\_shorten.py | Pass |

| REQ-SHORT-002 | Generate unique short code | src/utils/code\_generator.py, src/services/url\_service.py | tests/test\_shorten.py | Pass |

| REQ-SHORT-003 | Persist and delete URL mapping | src/repositories/url\_repository.py, src/services/url\_service.py, src/api/shorten.py | tests/test\_delete.py, tests/test\_shorten.py | Pass |

| REQ-SHORT-004 | Redirect short code to original URL | src/services/url\_service.py, src/api/redirect.py | tests/test\_redirect.py | Pass |

| REQ-SHORT-005 | Handle duplicate URLs idempotently | src/services/validation\_service.py, src/repositories/url\_repository.py, src/services/url\_service.py, src/api/shorten.py | tests/test\_shorten.py | Pass |

| REQ-SHORT-006 | Reject invalid URLs | src/services/validation\_service.py, src/schemas/url.py, src/api/shorten.py | tests/test\_validation.py | Pass |

| REQ-SHORT-007 | Reject malicious URLs | src/services/validation\_service.py, src/services/url\_service.py | tests/test\_validation.py | Pass |

| REQ-SHORT-008 | Track click count | src/repositories/url\_repository.py, src/services/url\_service.py | tests/test\_redirect.py, tests/test\_analytics.py | Pass |

| REQ-SHORT-009 | Track last accessed timestamp | src/repositories/url\_repository.py, src/services/url\_service.py | tests/test\_redirect.py | Pass |

| REQ-SHORT-010 | Track referrer | src/repositories/referrer\_repository.py, src/services/analytics\_service.py, src/api/redirect.py | tests/test\_analytics.py, tests/test\_redirect.py | Pass |

| REQ-SHORT-011 | Retrieve analytics | src/services/analytics\_service.py, src/api/analytics.py | tests/test\_analytics.py | Pass |

| REQ-SHORT-012 | Optional expiration dates | src/services/validation\_service.py, src/schemas/url.py, src/services/url\_service.py | tests/test\_expiry.py, tests/test\_shorten.py | Pass |

| REQ-SHORT-013 | Enforce expiry on redirect | src/services/url\_service.py, src/api/redirect.py | tests/test\_expiry.py, tests/test\_redirect.py | Pass |

| REQ-SHORT-014 | Consistent API error responses | src/main.py, src/exceptions.py, src/schemas/error.py, src/api/\* | tests/test\_validation.py, tests/test\_redirect.py, tests/test\_analytics.py | Pass |

