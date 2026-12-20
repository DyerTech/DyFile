# DT-DYFILE-MBB-002 — Expanded Master Build Packet
**Product:** DyFile  
**Originator:** Matt Dyer / Dyer-Tech  
**Status:** Build 001 repository baseline committed; product deployment is not complete.

## Product boundary
DyFile is an independent personal and team file intelligence platform. It is not DyerVault and does not require DyerVault, DyerLand, DyerGov or DyFy. Every integration is optional and isolated behind a versioned adapter contract.

## First deployment targets
1. Samsung Galaxy Book Pro Snapdragon ARM64 / Windows.
2. Samsung Galaxy A16 / Android.
3. Windows x64, macOS, iPhone/iPad, Linux and Chromebook-compatible clients.

The first supported runtime in this repository is a Python CLI. A Windows ARM64 desktop shell and Android app are not yet included.

## Build 001 implemented
- Local library initialization and passphrase authentication.
- Scrypt key derivation.
- AES-256-GCM chunk encryption with a domain-separated per-object key.
- SHA-256 content addressing, duplicate object reuse and integrity verification.
- Copy-only import with source-change detection.
- Search by asset name, export, disk status and audit-chain verification.
- SQLite metadata and transaction journal.
- Automated tests and cross-platform CI workflow.

## Shell: DyView
Planned shell is a native-feeling adaptive workspace with:
- Command Deck: unified command palette, quick actions and keyboard-first operation.
- Atlas View: spatial/graphical file navigation, nested folder expansion and multi-pane workspace.
- Lens Panel: contextual preview, metadata, provenance, versions and related assets.
- Pulse Console: device, sync, capacity, integrity and workload telemetry.
- Flow Studio: visual pipelines, trigger/action chains, dry-run, approvals and replay.
- Mesh Console: paired devices, transport status, route quality and transfer queues.
- Search Matrix: exact, metadata, full-text, semantic, temporal, visual, duplicate and relationship search.
- Saved workspaces, tabs, split views, accessible density modes and mobile touch layouts.

## Search: DyFind
Search precedence must preserve exact results while combining:
1. Exact name/path tokens.
2. Structured metadata filters.
3. Full-text index.
4. Semantic retrieval from optional local embeddings.
5. Visual similarity from optional local embeddings.
6. Time, device, project, provenance, version and activity facets.
7. Duplicate/near-duplicate and relationship queries.
Ranking is explainable. Offline exact and metadata search must remain fully functional without an AI model.

## Storage and reversibility
Collection is copy-only. Original source files must never be silently moved, renamed, overwritten or deleted. All state-changing actions use a durable transaction journal, explicit authorization, precondition checks, postcondition verification and compensating undo. Cache eviction may target only regenerable non-protected data. Sole verified copies and protected content are never automatically removed.

## Connectivity: DyMesh
Transport adapters are capability-detected and policy-selected:
- Wi-Fi/LAN: primary local transport.
- Wi-Fi Direct: router-independent link where OS/hardware permits.
- Bluetooth LE: discovery, pairing assistance and low-bandwidth control.
- Bluetooth Classic: only where the platform profile and device support it.
- USB: wired transfer or tethering.
- Mobile hotspot and cellular IP: remote path/failover when user permits.
- Ethernet: high-throughput local path.
- NFC: optional pairing bootstrap.
- Removable media: encrypted offline courier.
- Relay: optional, end-to-end encrypted and user-controlled.

Bluetooth is not assumed to be a bulk-transfer path. Simultaneous path aggregation is only enabled when the platform exposes usable paths and the protocol can maintain independent congestion, replay and integrity controls. A transport being listed is not evidence it has been implemented.

### Pairing and sync protocol
1. Device discovery; no auto-trust.
2. User-confirmed pairing with short-lived challenge.
3. Mutual device authentication.
4. Capability negotiation and revocation check.
5. Signed manifest exchange.
6. Transfer plan, quota and free-space check.
7. Resumable encrypted chunk transfer.
8. Chunk/object verification.
9. Version-aware reconciliation.
10. Commit, audit and recovery checkpoint.

Concurrent edits preserve both versions. Wall-clock timestamps alone are not conflict authority.

## Multi-user and multi-tenant architecture (required before team/hosted release)
Build 001 is single-library and does not implement tenant isolation. Do not expose it as a multi-tenant service.

Target design:
- Tenant is the top-level security and billing boundary.
- Every tenant-owned row carries tenant_id; database access is mediated by a tenant-scoped repository and transaction context.
- Tenant context is derived only from a verified session/service credential, never from a caller-supplied tenant header alone.
- Composite tenant_id + resource_id keys and foreign keys prevent cross-tenant references.
- Separate tenant encryption keys; envelope encryption with a versioned key-encryption key and rotation protocol.
- No cross-tenant content deduplication by default; it can leak file-existence information.
- Roles: tenant_owner, tenant_admin, security_admin, editor, contributor, viewer, auditor, integration_service.
- Resource-level grants and explicit capability scopes supplement roles.
- MFA/passkeys for privileged accounts; short-lived access tokens, refresh-token rotation, session revocation and device trust.
- Tenant quotas for storage, ingest, egress, indexing, AI/model calls, API rate and connector runs.
- Audit records include tenant, actor, device, action, target, authorization decision, correlation ID and tamper-evident digest.
- Tenant export, retention, legal hold and deletion workflows are separate, reviewed and auditable.
- No administrator may silently cross tenant boundaries; break-glass access requires time-limited authorization and immutable audit.
- Isolation acceptance tests attempt IDOR, cross-tenant search, object fetch, export, preview, sync, cache and connector abuse.

### Low-friction onboarding
Tenant creation provisions a default workspace, owner account, personal device profile, quota policy, encryption key and recovery checklist in one idempotent workflow. Invitations use expiring single-use tokens. First-run setup offers device pairing and import-source selection with explicit scopes. No user is forced to configure transport internals.

## Plugin, connector and pipeline system
Connectors run outside the core process and declare:
- Signed manifest, vendor/project identity, version and compatibility.
- Requested capabilities and data scopes.
- Supported events, actions and schemas.
- Secret references (never plaintext credentials in manifests).
- Health check, rate limits, timeout, retry and idempotency behavior.
- Data residency and egress classification.
- Revocation and uninstall behavior.

The plugin runtime is deny-by-default. No arbitrary native plugin code runs inside the storage core. Connectors receive short-lived scoped grants and access only to selected collections/files. Every export is previewable and auditable.

Pipeline model: trigger → filter → transform → approval gate → action → verification → audit. Each run has an idempotency key, immutable input snapshot, bounded retries, timeout, cancellation and replay protection. AI providers are optional adapters; prompts and file content are not sent without explicit user approval. Local-only workflows remain first-class.

## Security baseline
- AES-256-GCM for object encryption; SHA-256 content identity.
- Argon2id or scrypt password KDF with versioned parameters and migration.
- Ed25519 device identity and signed manifests; X25519 or a reviewed protocol for session key establishment.
- OS/hardware-backed secret storage where available.
- Authenticated IPC and network sessions; no unauthenticated listeners.
- Safe preview/archive parsing in constrained workers.
- Replay defense, quotas, resource limits and schema validation.
- Signed software updates and reproducible release provenance.
- Key rotation, tested recovery and independent security review before production claims.

## API families
Versioned contracts: tenants, identities, sessions, devices, collections, assets, versions, objects, search, preview, transactions, recovery, sync, capacity, security, analytics, connectors, pipelines, import and export. Local IPC is preferred for desktop; remote service endpoints require mutual authentication, tenant scoping and per-operation authorization.

## Release gates
- B001: local encrypted CLI baseline (committed).
- B002: metadata confidentiality, key lifecycle, migrations, crash recovery and hardening.
- B003: DyView Windows ARM64 shell and signed installer.
- B004: Android application and Storage Access Framework.
- B005: authenticated Wi-Fi/LAN pairing and resumable transfer.
- B006: Bluetooth discovery, Wi-Fi Direct and USB capability adapters.
- B007: multi-user identity, tenant isolation, RBAC/ABAC, quotas and audit.
- B008: DyFind advanced indexes and DyView search experience.
- B009: DyPeek, DyLens, DyGraph, DySort, DyStack and reversible workflows.
- B010: plugin runtime, connector SDK and Flow Studio.
- B011: DyPulse, DyPredict, DyCapacity and DyRepair.
- B012: cross-platform clients, signed updates, recovery drills and independent security review.

A release is production-ready only after all applicable acceptance gates pass on named target hardware and the security review is closed.
