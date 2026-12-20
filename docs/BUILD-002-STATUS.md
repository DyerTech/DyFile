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
| Tenant-safe object storage | Not implemented | Release blocker |
| DyView static shell | Implemented in source; served by local service | Shell increment |
| Authenticated local read service | Implemented in source; loopback-only; bearer token; read-only routes | New vertical slice; CI pending |
| Live managed asset listing | UI reads actual local catalog through authenticated API | New vertical slice; CI pending |
| Live library status | UI reads actual local status through authenticated API | New vertical slice; CI pending |
| Audit-chain verification view | UI reads verification result through authenticated API | New vertical slice; CI pending |
| Import through UI/API | Not implemented | Next data-plane increment |
| Android client | Not implemented | Release blocker |
| DyMesh pairing and network sync | Not implemented; intentionally disabled | Security gate |
| Device deployment | Not performed | Requires physical hardware testing |
| Production release | Not approved | Requires all release gates |

The local service is deliberately bound to 127.0.0.1 and is not a network synchronization endpoint. It must not be used as a multi-user service. The identity module remains separate from the Build 001 single-library data plane; tenant-keyed encrypted storage, composite tenant/resource constraints, per-tenant keys, quotas and isolation tests remain mandatory before multi-user file access.
