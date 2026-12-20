# DyFile Build 002 — Sovereign Multi-User Core and DyView

**Product:** DyFile (independent Dyer-Tech product)  
**Build:** 002  
**Originator:** Matt Dyer / Dyer-Tech  
**Status:** implementation in progress; tenant identity foundation and static DyView presentation shell committed, not yet a production multi-tenant storage service.

## Security order

1. Establish tenant and identity boundaries.
2. Bind all storage metadata and object operations to a verified tenant context.
3. Add capability-based authorization, quotas, audit, and recovery.
4. Build DyView against stable local service contracts.
5. Only then add device synchronization and external connectors.

Network listeners, sync transports, and third-party integrations remain disabled until tenant-scoped storage enforcement is complete.

## Implemented in this increment

- Tenant, user, membership, invitation, session, usage, and tenant-audit tables.
- One-time first-owner bootstrap per library, followed by owner-authorized creation of additional independent tenants.
- Scrypt password hashing with unique random salt and constant-time verifier comparison.
- Opaque random session tokens; only SHA-256 token digests are stored.
- Tenant-scoped authentication; a user must be an active member of the selected active tenant.
- Server-side role-to-capability checks.
- Single-use, expiring invitations; owner/admin capability required to issue.
- Membership revocation also revokes that member's active sessions.
- Session revocation and tenant summary.
- Login failure counters and bounded temporary lockout after repeated failures.
- Schema creation is idempotent and additive; Build 001 tables are not dropped or rewritten.

## Roles and capabilities

- `tenant_owner`: tenant lifecycle, member management, security, files, audit and integration policy.
- `tenant_admin`: operational tenant and member administration; cannot grant owner status.
- `security_admin`: security policy, audit and read access.
- `editor`: read/write/export.
- `contributor`: read/write without export.
- `viewer`: read-only.
- `auditor`: read and audit.

Role assignment is deny-by-default. Ownership transfer is intentionally not implemented as a casual membership update.

## Important boundary: not yet tenant-safe file storage

Build 001's `assets` and `objects` tables are still single-library scoped and its CLI is a local owner workflow. Build 002 identity primitives do **not** yet make those legacy file APIs tenant-safe. Do not expose them through a multi-user server, API, sync service, or connector. The next storage increment must introduce tenant-keyed object namespaces and composite tenant/resource foreign keys, then route every read/write/export/search through an authenticated principal.

## DyView delivery architecture

DyView is a client shell, not a security boundary. It must call a local service contract and render only capabilities returned for the authenticated tenant. The backend must independently authorize every action. UI hiding is never authorization.

Initial desktop target: Windows ARM64 Galaxy Book Pro, with x64 Windows and macOS follow-on. Android A16 companion follows via Android Storage Access Framework and OS-compliant background work. No claim of device compatibility until physical acceptance tests pass.

## Runtime configuration and updatability

- Data schema uses additive, versioned migrations; startup checks schema compatibility before writes.
- Product modules and UI bundles are versioned separately from user data.
- Updates are signed, staged, health-checked, and rollback-capable; no self-modifying executable code.
- Plugin manifests are declarative and capability-scoped. Native plugin code is not loaded into the core process.
- Connector and plugin activation requires explicit tenant-owner/admin authorization and a data-scope grant.
- Feature flags are tenant-scoped configuration, not arbitrary code execution.
- Offline operation remains first-class; no external cloud is required for local library use.
- Update packages can be imported through an offline signed-package path when that channel is implemented.

## Remaining Build 002 gates

- Tenant-scoped encrypted object storage and metadata; no cross-tenant deduplication.
- Transactional storage migration and rollback.
- Password reset and recovery-key lifecycle.
- MFA/passkeys and device enrollment.
- Tenant quota enforcement at import/export/transfer boundaries.
- Ownership transfer and break-glass policy.
- Audit-chain signing and verification for tenant audit events.
- API/service boundary with request-size, rate, replay, and origin protections.
- DyView authenticated service integration, desktop packaging, and native packaging.
- Search index, event model, and operational telemetry.
- Automated isolation tests for IDOR, cross-tenant listing, object fetch, export, search, caches, invitations, and revoked sessions.
- Windows ARM64 and Android physical acceptance.
- Backup/restore drills, signed update channel, SBOM, dependency/license review, and independent security review.

No network service or external connector should ship before the tenant-scoped storage gates pass.
