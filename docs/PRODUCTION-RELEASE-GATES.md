# DyFile Production Release Gates
**Document:** DT-DYFILE-PRG-001  
**Owner:** Matt Dyer / Dyer-Tech  
**Target:** Production multi-user and network-capable file platform  
**Disposition:** NO-GO until every applicable gate is evidenced and signed off.

This is the controlling acceptance register for production readiness. Source code existing is not the same as a feature being integrated, tested, secure, packaged, deployed, or accepted. No item may be marked complete from design intent alone.

## Evidence vocabulary

- **Specified:** requirements and interfaces documented.
- **Implemented:** code exists in the designated branch.
- **Integrated:** complete runtime path is connected end-to-end.
- **Tested:** automated test output exists for the exact commit.
- **Accepted:** required tests, review, and target-environment evidence meet the gate.
- **Deployed:** installed and operated in the named production environment with rollback available.

Every passed gate must link a commit SHA, build digest, test run, test artifact/log, platform and reviewer. Missing evidence means **not passed**.

## Gate 0 — Repository confidentiality and IP controls

- [ ] GitHub repository visibility set to Private and independently re-checked.
- [ ] Review repository history, forks, clones, caches, release assets and access logs for exposure.
- [ ] Rotate any credentials, tokens, signing keys or secrets ever committed; scan full Git history.
- [ ] Remove secrets from source and CI logs; use scoped secret storage for CI-only credentials.
- [ ] Confirm branch protection, required reviews, status checks, least-privilege GitHub permissions and protected release tags.
- [ ] Retain DT-DYFILE-IP-001 and third-party license notices.
- [ ] Complete DYID IP License issuance, validation, signed written permission and revocation policy before third-party distribution. Documentation alone is not technical enforcement.
- [ ] Audit dependencies, generated assets, contributions, fonts, icons and copied code for license compatibility and provenance.
- [ ] Keep proprietary notices distinct from third-party licenses; do not claim ownership of external components.

**Current blocker:** GitHub repository metadata reports visibility as Public. The available GitHub connector cannot mutate repository visibility.

## Gate 1 — Security architecture and threat model

- [ ] Maintain a formal threat model covering malicious tenant, compromised user/device, malicious administrator, local malware, network attacker, supply-chain compromise, data theft, ransomware, denial of service, insider threat and physical loss.
- [ ] Define boundaries: process, OS user, tenant, workspace, object, device, connector, update and administrative control plane.
- [ ] Define trust assumptions and residual risks; no absolute-security claims.
- [ ] Separate control plane, data plane, device plane, connector workers and update authority.
- [ ] Default-deny every capability, route, resource and integration.
- [ ] Define secure profiles for local-only, LAN, remote-access and air-gapped modes.
- [ ] Conduct independent architecture and code review before production approval.

## Gate 2 — Tenant isolation and identity

- [ ] Integrate identity/session authentication into every API request and every file operation.
- [ ] Derive tenant identity only from a verified, unrevoked principal/session; reject caller-supplied tenant identifiers as authority.
- [ ] Enforce tenant scoping at repository/data-access layer, not only route handlers.
- [ ] Ensure every tenant-owned table has tenant ownership and composite foreign keys where applicable.
- [ ] Apply tenant scope to list, search, preview, thumbnail, metadata, object read, import, export, version, audit, quota, cache, background job, connector and sync paths.
- [ ] Eliminate cross-tenant object existence leakage and cross-tenant deduplication by default.
- [ ] Ensure caches, temporary files, logs, metrics, errors, indexes and backup/restore paths cannot cross tenant boundaries.
- [ ] Enforce RBAC plus resource-level capability checks on every operation.
- [ ] Implement MFA/passkeys for privileged accounts, session expiry, refresh-token rotation, replay defense, device binding, lockout/rate limiting and secure account recovery.
- [ ] Implement safe invitation issuance/acceptance, revocation, ownership transfer and audited break-glass access.
- [ ] Test IDOR, confused-deputy, privilege escalation, stale/revoked sessions, races and tenant-ID substitution.

**Acceptance:** adversarial tests demonstrate isolation across all data and operational paths; independent reviewer signs off.

## Gate 3 — Cryptographic design and key lifecycle

- [ ] Review cryptographic protocol; use vetted libraries and established constructions only.
- [ ] Version KDF parameters, salt handling, derivation labels, object format and nonce policy.
- [ ] Define tenant key hierarchy and envelope encryption; do not derive long-term tenant keys solely from a user password.
- [ ] Protect key-encryption keys using OS/hardware-backed storage where available; document portable/offline recovery.
- [ ] Implement key rotation, rewrap, credential change, revocation, compromise response and disaster recovery.
- [ ] Ensure unique nonces per AES-GCM key and robust chunk index/length/AAD validation.
- [ ] Authenticate metadata, manifests, names, object references and transfer state; encrypt sensitive metadata at rest.
- [ ] Define cryptographic erasure only where key lifecycle and backups make the claim valid.
- [ ] Sign audit checkpoints and release manifests with detached Ed25519 signatures; keep private signing keys outside source and build artifacts.
- [ ] Test corruption, truncation, bit flips, wrong-key, nonce/format misuse, interrupted writes and recovery.
- [ ] Produce cryptographic inventory and rationale; hashes alone do not prove ownership.

## Gate 4 — Tenant migration, rollback and recovery

- [ ] Specify a versioned, idempotent migration from Build 001 single-library objects to tenant partitions.
- [ ] Inventory and verify every source row/object before migration; preserve originals until acceptance.
- [ ] Snapshot database and encrypted object store; verify backup integrity before writes.
- [ ] Use a journaled migration state machine with per-object checkpoints and deterministic replay.
- [ ] Verify object hashes and AEAD tags before and after migration.
- [ ] Map each legacy asset to exactly one destination tenant by explicit owner approval; never infer tenant ownership.
- [ ] Detect collisions, orphan rows, missing objects, duplicate references and unsupported formats.
- [ ] Provide dry-run, progress, pause/resume, rollback and post-migration reconciliation.
- [ ] Keep legacy read-only recovery path until migration acceptance and backup restore drill succeed.
- [ ] Test process termination, power loss, disk full, database busy/corrupt, permission errors and partial migration.
- [ ] Never delete legacy source data automatically as part of migration.

## Gate 5 — Network service and API security

- [ ] Separate loopback desktop service from network service; no accidental bind to 0.0.0.0 or ::.
- [ ] Use authenticated TLS for network service; require mutual device authentication for trusted device-to-device sessions.
- [ ] Use a reviewed protocol for key agreement and session encryption; Ed25519 identity signatures alone are not an encryption/key-agreement protocol.
- [ ] Enforce strict Host/origin policy, CSRF defense, CORS deny-by-default, content-type/schema validation, body/header limits, timeouts, connection caps and rate limits.
- [ ] Add request IDs, idempotency keys, replay protection, pagination, bounded query complexity and safe error handling.
- [ ] Ensure no secrets in URLs, logs, crash dumps, browser storage or analytics.
- [ ] Apply network segmentation, firewall guidance, service account least privilege and explicit remote-access opt-in.
- [ ] Prevent SSRF, path traversal, symlink attacks, archive bombs, decompression bombs, MIME sniffing and unsafe preview execution.
- [ ] Test malformed HTTP, slow clients, connection exhaustion, oversized payloads and concurrent operations.
- [ ] Prevent tunnel/reverse-proxy exposure unless explicitly supported with secure configuration.

## Gate 6 — Device identity, pairing and trust

- [ ] Create per-device Ed25519 identity keys with protected private-key storage.
- [ ] Implement user-confirmed pairing with short-lived random challenges, transcript binding, anti-replay and mutual proof of possession.
- [ ] Negotiate protocol version, capabilities, tenant/workspace scope, device policy and expiry.
- [ ] Bind sessions and transfers to authenticated device identity.
- [ ] Implement device inventory, suspend, revoke, re-enroll and lost-device recovery.
- [ ] Require explicit approval for new device and sensitive capability grants.
- [ ] Provide signed device manifests and safe offline expiry behavior.
- [ ] Test cloned identity, replay, downgrade, MITM, revoked device, clock skew and interrupted pairing.

## Gate 7 — Resumable synchronization and consistency

- [ ] Define immutable content manifests and versioned asset identity.
- [ ] Implement chunked transfer with authenticated chunk indices, sizes, hashes/tags, transfer IDs and expiry.
- [ ] Persist transfer checkpoints safely; support pause/resume after app restart, network change and device reboot.
- [ ] Revalidate peer identity and authorization on every resumed session.
- [ ] Implement bounded retries, backoff, congestion control, duplicate suppression and idempotent commit.
- [ ] Define conflict handling; preserve both versions rather than silently overwrite.
- [ ] Verify complete object before publication; incomplete content is never visible as committed.
- [ ] Implement tombstones and explicit deletion propagation only after policy authorization.
- [ ] Test loss, reordering, duplication, corruption, disconnect, storage exhaustion, concurrent edits and stale manifests.
- [ ] Implement transports independently: Wi-Fi/LAN first; USB/removable media; Wi-Fi Direct if OS permits; BLE for discovery/control unless bulk capability is proven; cellular/hotspot only by explicit policy.

## Gate 8 — Storage engine, transactions and capacity

- [ ] Make import, export, rename, move, version, delete, restore and migration transactional with journal and recovery.
- [ ] Use atomic publication and no-overwrite semantics; fsync files and parent directories where supported.
- [ ] Define SQLite concurrency/WAL policy, lock timeouts, backup API and corruption recovery; evaluate server DB for multi-host deployment.
- [ ] Enforce quota reservations atomically across concurrent requests and all transfer paths.
- [ ] Implement capacity guardian with reserved free space, inode/file-count limits, temporary-space accounting and emergency stop.
- [ ] Never automatically delete sole verified copies or protected content.
- [ ] Ensure cache eviction touches only regenerable cache objects.
- [ ] Implement backup schedules, retention, immutable/offline backup option, restore verification and RPO/RTO targets.
- [ ] Test disk full, quota race, process kill, power loss, permissions, symlink races and filesystem differences.

## Gate 9 — Search, preview and file safety

- [ ] Implement tenant-scoped exact and metadata search first; full-text/semantic search remains optional and local-first.
- [ ] Ensure indexes are tenant partitioned, access-controlled and rebuildable.
- [ ] Explain ranking and provide predictable exact-match precedence.
- [ ] Run preview, thumbnail, archive and document parsers in constrained workers with resource limits.
- [ ] Disable active content and scripts in previews; never execute imported content.
- [ ] Validate MIME from content and treat filename extension as untrusted.
- [ ] Implement safe archive extraction with traversal, symlink, entry-count, nesting and decompression-ratio defenses.
- [ ] Test malformed media/documents, parser crashes, malicious archives and huge files.

## Gate 10 — UI, accessibility and user safety

- [ ] Connect DyView exclusively to authenticated service contracts; UI state is never an authorization boundary.
- [ ] Provide clear tenant/device identity, permission scope, sync state, conflict state and data residency indicators.
- [ ] Require explicit confirmation for destructive, export, sharing, administrative and external-egress actions.
- [ ] Preserve copy-only import semantics and provide source/destination receipts.
- [ ] Provide accessible keyboard navigation, screen-reader semantics, contrast, reduced motion and responsive layouts.
- [ ] Ensure no external fonts, analytics, telemetry or remote scripts are required.
- [ ] Test browser security headers, CSP, DOM injection/XSS, token lifetime, tab close and service shutdown.
- [ ] Provide clear failure states, recovery guidance and non-misleading metrics.

## Gate 11 — Integrations, plugins and automation

- [ ] Keep integrations disabled by default and independent of the storage core.
- [ ] Use declarative signed manifests and versioned schemas; no arbitrary plugin code in core process.
- [ ] Isolate connector workers with least privilege, resource limits and egress controls.
- [ ] Require tenant-owner approval and per-collection/file data-scope grants.
- [ ] Store credentials in OS secret store; never persist plaintext credentials in repo, manifests or logs.
- [ ] Provide dry-run, preview, approvals, cancellation, idempotency, bounded retries and complete audit.
- [ ] Require explicit consent before sending content to external AI providers or cloud drives.
- [ ] Implement connector revocation, secret rotation, data deletion and audit export.
- [ ] Test malicious connector, overbroad scope, credential theft, retry storms and provider outage.

## Gate 12 — Audit, telemetry and administration

- [ ] Record actor, tenant, device, action, target, decision, correlation ID, timestamp and result.
- [ ] Separate audit logs from mutable application data; protect integrity and access.
- [ ] Sign periodic audit checkpoints and provide independent verification.
- [ ] Do not log passwords, tokens, private keys, raw file contents or sensitive filenames by default.
- [ ] Provide tenant-level usage, capacity, security events and service health without cross-tenant leakage.
- [ ] Establish alerting, incident response, vulnerability disclosure, key compromise and breach procedures.
- [ ] Multi-party signatures for high-impact operations require distinct principals, replay-safe challenges, policy enforcement and atomic DB transaction binding.
- [ ] Define emergency shutdown and restoration authority without allowing one compromised admin/device to bypass tenant safeguards.

## Gate 13 — Updates, supply chain and provenance

- [ ] Build reproducible signed artifacts for each supported architecture.
- [ ] Generate SBOM (SPDX or CycloneDX), dependency/license report and vulnerability scan for every release.
- [ ] Sign release manifests and package hashes with offline/HSM-protected release keys.
- [ ] Verify signature, signer policy, product identity, version, architecture, downgrade policy and compatibility before install.
- [ ] Stage updates, health-check, atomically activate and roll back on failure.
- [ ] Separate build, signing and deployment identities; protect CI permissions and provenance.
- [ ] Pin actions/dependencies by immutable digest where practical and review supply-chain changes.
- [ ] Never embed private signing keys or license issuer secrets in client binaries.
- [ ] Test tampered package, invalid signer, expired/revoked key, downgrade, interrupted update and rollback.

## Gate 14 — Packaging and target hardware

- [ ] Produce signed Windows ARM64 installer and validate clean install, upgrade, uninstall and rollback on Galaxy Book Pro Snapdragon.
- [ ] Validate ARM64 native dependencies, file locking, path handling, Defender, permissions, DPAPI/Windows Hello integration and sleep/resume.
- [ ] Build Android app using Storage Access Framework and OS-compliant background execution.
- [ ] Validate Galaxy A16 install, permissions, scoped storage, battery restrictions, background transfer, network changes and app process death.
- [ ] Verify Windows ARM64 ↔ Android pairing, transfer and recovery on physical devices.
- [ ] Test other platforms only when corresponding native/client implementations exist.
- [ ] Publish an explicit supported-platform matrix; no platform is supported by inference.

## Gate 15 — Quality, performance and resilience

- [ ] Run unit, integration, end-to-end, migration, fuzz, property-based, concurrency and adversarial security tests.
- [ ] Run static analysis, type checks, dependency audit, secret scan and coverage thresholds.
- [ ] Define and measure workload-based throughput, latency, memory, CPU, battery, disk I/O and startup targets.
- [ ] Benchmark large files, many small files, large catalogs, concurrent tenants and low-resource devices.
- [ ] Exercise soak tests, crash loops, network partitions, disk pressure and recovery.
- [ ] Test Windows ARM64 and Android physical devices; emulation is supplementary only.
- [ ] Require zero known critical/high vulnerabilities or documented, time-bounded exceptions approved by owner/security reviewer.
- [ ] Do not claim sub-millisecond telemetry, certification, or production scale without measured evidence.

## Gate 16 — Operations, privacy and commercial readiness

- [ ] Define deployment topology, tenancy model, supported capacity, network trust boundary and operator responsibilities.
- [ ] Establish secure installation, bootstrap, admin recovery, backup, restore, upgrade, rollback and decommission runbooks.
- [ ] Define data classification, retention, export, deletion, account closure and incident notification procedures.
- [ ] Define service-level objectives, support channel, maintenance windows and release lifecycle.
- [ ] Complete privacy/security review for telemetry, connectors, AI or external egress.
- [ ] Complete applicable legal, privacy, export-control and contractual review for intended markets.
- [ ] Publish terms, privacy notice, license terms and third-party notices before commercial customer use.
- [ ] Maintain a release decision record signed by product owner and security reviewer.

## Current known release blockers

1. Repository is reported Public by GitHub metadata despite proprietary-use policy.
2. Latest CI run on commit `e957387a8fe9107c1b384485e4338a6a533f5273` reports 27 passed / 1 failed in Ubuntu Python 3.13; stale UI test expects import disabled.
3. Tenant store is not integrated into HTTP service or DyView; legacy single-library API remains active.
4. No migration, rollback or recovery workflow for Build 001 assets into tenant partitions.
5. No network service, TLS/mTLS, device identity/pairing, or resumable synchronization.
6. No Windows ARM64 package or Galaxy A16 Android client/hardware acceptance.
7. Key rotation/recovery, MFA/passkeys, signed audit checkpoints, signed updates and SBOM pipeline incomplete.
8. No independent penetration test, cryptographic review, backup/restore drill or production operations acceptance.
9. DYID IP license technical validation is not implemented.
10. No production release approval exists.

## Release rule

Production multi-user/network release is prohibited until all mandatory gates above are accepted for the exact release candidate. A passing CI matrix is necessary but not sufficient. Any failed isolation, key-management, migration, device-authentication, backup/restore or security-review gate is an automatic NO-GO.
