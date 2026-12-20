# Build 002 operational status

| Area | Evidence state | Status |
|---|---|---|
| Encrypted local object store | Implemented in source; per-object keys derived with HMAC-SHA256; CI result tracked per commit | Build 001 foundation |
| Copy-only import and export | Implemented in source; original source remains untouched on import | Build 001 foundation |
| Tenant identity schema | Implemented in source | New |
| Owner bootstrap | Implemented in source; tests added | New |
| Tenant-scoped login/session | Implemented in source; tests added | New |
| RBAC capability checks | Implemented in source; tests added | New |
| Invitations/revocation | Implemented in source; tests added | New |
| Tenant-scoped encrypted object store | Implemented in new `dyfile/tenant_store.py`; tenant-derived object keys, tenant-specific object paths, composite tenant/object keys, quota reservation and encrypted filenames; automated tests added; CI currently failing and requires diagnosis | Implemented, not yet accepted |
| DyView static shell | Implemented in source; served by local service | Shell increment |
| Authenticated local service | Implemented in source; loopback-only; bearer token; bounded import and verified export; origin and filename checks; automated tests added; CI currently failing and requires diagnosis | Implemented, not yet accepted |
| Live managed asset listing | UI reads actual local catalog through authenticated API | New vertical slice; CI pending |
| Live library status | UI reads actual local status through authenticated API | New vertical slice; CI pending |
| Audit-chain verification view | UI reads verification result through authenticated API | New vertical slice; CI pending |
| Import through UI/API | Implemented in source; raw streaming uploads capped at 256 MiB, staging cleanup, source copy-only; tests added | Implemented, not yet accepted |
| Android client | Not implemented | Release blocker |
| DyMesh pairing and network sync | Not implemented; intentionally disabled | Security gate |
| Device deployment | Not performed | Requires physical hardware testing |
| Production release | Not approved | Requires all release gates |

The local service is deliberately bound to 127.0.0.1 and is not a network synchronization endpoint. It continues to serve the legacy single-library UI data plane; tenant storage is implemented as a separate authenticated service layer and is not yet wired into the HTTP API or DyView. Multi-user access remains disabled until identity/session authentication is connected end-to-end, all data-plane operations use the tenant store, migration/rollback is implemented, and the complete test matrix passes. No network pairing or Android deployment is claimed.

## IP and release authorization gate

- Proprietary-use terms: documented in `docs/IP-OWNERSHIP-AND-USE.md` (DT-DYFILE-IP-001).
- Public-use authorization: not granted by this repository or by possession of source/build artifacts.
- Required third-party authorization: both a current DYID IP License Number and separate written permission/license signed by Matt Dyer, with explicit scope.
- Runtime DYID license validation/enforcement: **not implemented**. The documentation is a notice and release-policy gate, not a technical DRM or authorization control.
- Third-party dependency licensing: remains independent and must be audited before any distribution.
