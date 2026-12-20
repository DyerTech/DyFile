# DyFile

**DT-DYFILE-MBB-002 · Build 002 · 0.2.0-alpha**  
**Originator:** Matt Dyer / Dyer-Tech  
**Repository:** private Dyer-Tech GitHub

DyFile is an independent, local-first file management platform. It is separate from DyerVault and does not require another Dyer-Tech platform.

## Build status

Build 001 provides a local encrypted file-library foundation. Build 002 adds the first tenant identity and access-control foundation. It is still an engineering alpha, not a finished multi-user storage product.

### Build 001 capabilities
- Encrypted content objects using AES-256-GCM and per-object key derivation.
- Copy-only import, SHA-256 content addressing, integrity verification and export.
- SQLite metadata, transaction journal and audit hash chain.

### Build 002 capabilities
- First-owner bootstrap and owner-authorized creation of additional tenant workspaces.
- Tenant-scoped user membership and authentication.
- Scrypt password hashes and opaque revocable sessions.
- Server-side RBAC capability checks.
- Expiring single-use invitations.
- Membership revocation and session invalidation.
- Tenant usage/quota metadata foundation and tenant audit records.

### DyView shell preview

The static shell can be previewed locally without a cloud service:

\`\`\`powershell
py -m http.server 8080 --directory ui
\`\`\`

Open the local server address in a browser. The UI will clearly report that the core service is disconnected; import, device discovery, and data operations remain disabled until authenticated service integration is implemented.

## Critical security limitation

The original Build 001 file catalog and object APIs are still single-library scoped. The new identity module is not permission to expose those APIs to multiple users. Do not run DyFile as a network service or connect sync/connectors until tenant-keyed storage and enforcement are complete. See [Build 002 engineering record](docs/DT-DYFILE-BUILD-002.md).

## Install and test

Python 3.11+:
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
pytest
```

Build 001 local-library use remains available through the `dyfile` CLI. Never place the only copy of important data in an alpha build; maintain an independent backup.

## Updatability

DyFile is designed for independently versioned application modules, additive database migrations, tenant-scoped configuration, signed update packages, and declarative capability-scoped plugins. The signed update manager and plugin runtime are future release gates; the architecture does not claim they are implemented today.

## Ownership and third-party notices

Project originator/owner attribution: Matt Dyer / Dyer-Tech. Third-party dependencies retain their respective licenses. This attribution is provenance metadata, not legal advice or a guarantee of rights beyond applicable law.
