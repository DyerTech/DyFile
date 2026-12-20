# DyFile
**DT-DYFILE-MBB-002 · Build 001 · 0.1.0-alpha**  
**Originator:** Matt Dyer / Dyer-Tech  
**Repository:** DyerTech/DyFile

DyFile is an independent, local-first personal file library. It is separate from DyerVault. Build 001 establishes an executable encrypted-storage foundation; it is not yet the finished universal multi-user product.

> **PROPRIETARY SOFTWARE — NO PUBLIC-USE LICENSE IS GRANTED.** Repository visibility does not grant permission to use, copy, modify, distribute, commercialize, sublicense, train models on, or create derivative works from Dyer-Tech-owned DyFile intellectual property. Public or third-party use requires a valid DYID IP License number and a separate written agreement signed by Matt Dyer, owner of Dyer-Tech, expressly authorizing the specific use. See [LICENSE](LICENSE) and [IP ownership and licensing terms](docs/IP-OWNERSHIP-AND-LICENSE.md).

## Implemented in Build 001
- Local encrypted library initialization.
- Passphrase-derived 256-bit key (scrypt).
- AES-256-GCM authenticated chunk encryption with per-object derived keys.
- SHA-256 content addressing and duplicate-object reuse.
- Copy-only import; source files are never moved or deleted.
- Source mutation detection during import.
- Search by asset name.
- Integrity verification and safe export.
- SQLite metadata, transaction journal and tamper-evident audit chain.
- Disk/library status and automated tests.

## Not yet production-complete
The following remain release gates and must not be represented as implemented: DyView desktop shell, Android application, Windows ARM64 installer, Apple clients, multi-user/multi-tenant authorization and isolation, device pairing, Wi-Fi/LAN/Wi-Fi Direct/Bluetooth/USB/cellular transports, DyMesh synchronization, plugin runtime, external connectors, full-text/semantic search, hardware-backed key management, password recovery, metadata encryption, signed update channel, disaster recovery testing and independent security audit.

## Runtime
Python 3.11+. Install:
\`\`\`powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
pytest
\`\`\`

Initialize:
\`\`\`powershell
dyfile --vault "$env:USERPROFILE\DyFileLibrary" init --name "Galaxy Book Pro"
\`\`\`
Then import, search, verify and export:
\`\`\`powershell
dyfile --vault "$env:USERPROFILE\DyFileLibrary" import "C:\Users\You\Documents\example.pdf"
dyfile --vault "$env:USERPROFILE\DyFileLibrary" list --search "example"
dyfile --vault "$env:USERPROFILE\DyFileLibrary" status
dyfile --vault "$env:USERPROFILE\DyFileLibrary" audit-verify
\`\`\`

## Data and security notes
Content objects are encrypted. SQLite metadata, filenames and source path hints are not encrypted in this build. There is no network listener or cross-device sync. Losing the passphrase means losing access. Keep an independent backup; do not use this build as the only copy of important data. No independent security audit has been performed.

## Release discipline
Implemented, automated-tested, device-tested and production-deployed are separate evidence states. CI can validate source on GitHub-hosted runners; it cannot establish that DyFile works on the physical Galaxy Book Pro Snapdragon or Galaxy A16. Those devices require explicit installation and acceptance testing.

## Ownership and third-party notices
Project originator and owner assertion: Matt Dyer / Dyer-Tech. Third-party dependencies remain under their own licenses. This notice records the project owner's assertion; it is not a legal opinion or substitute for applicable IP formalities. See the proprietary license terms.
