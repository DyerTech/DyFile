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

### Run the authenticated local DyView workspace

After installing the package, initialize a library once if you do not already have one:

```powershell
dyfile --vault "$HOME/DyFileLibrary" init
```

Start the local workspace:

```powershell
dyfile --vault "$HOME/DyFileLibrary" serve
```

Enter the library passphrase when prompted. The service validates the passphrase before listening, binds only to 127.0.0.1, and prints a one-time bearer token. Open http://127.0.0.1:8741 on the same device, select **Connect local service**, and paste the token. The token remains in the current browser tab's session storage; stopping the service revokes it.

The local service exposes authenticated managed-asset listing, filename filtering, library status, audit-chain verification, bounded copy-only file import (256 MiB per file), and verified decrypted export. Import and export are enabled in DyView. Collections, device pairing, synchronization, and multi-user file access are not enabled. The separate tenant storage foundation is not yet connected to this UI/API; do not treat the current local service as multi-tenant.

See [Local service contract and security boundary](docs/LOCAL-SERVICE.md).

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

## Proprietary IP and restricted use

DyFile is a private, proprietary Dyer-Tech project and is not approved for public use, deployment, distribution, resale, sublicensing, or derivative use. Any third-party use requires **both** a current DYID IP License Number issued or recognized by Matt Dyer / Dyer-Tech **and** separate written permission or a license instrument signed by Matt Dyer that defines the authorized scope. A license number alone, repository access, or possession of a copy grants no use rights. All rights in original DyFile materials owned or controlled by Matt Dyer / Dyer-Tech are reserved. Third-party and open-source components remain governed by their own licenses; they are not claimed as Dyer-Tech-owned IP. See [DT-DYFILE-IP-001 — Proprietary IP and Restricted-Use Terms](docs/IP-OWNERSHIP-AND-USE.md). This project notice is not a substitute for a lawyer-reviewed license agreement.
