# DyFile Security Policy
DyFile Build 001 is an early local-storage implementation and has not undergone independent security review.

## Current controls
- No network listener or remote pairing.
- AES-256-GCM authenticated chunk encryption.
- Scrypt-derived vault key and domain-separated per-object key.
- SHA-256 content addressing and verification.
- Copy-only source ingestion.
- SQLite transactions and tamper-evident audit chain.

## Known limitations
- Database metadata, filenames and source path hints are plaintext.
- No hardware-backed key store, recovery or rotation workflow.
- Audit chain is not independently signed or externally anchored.
- No multi-tenant authorization boundary or cross-device sync in Build 001.
- No signed update channel or sandboxed plugin runtime.
- No independent penetration test or cryptographic audit.

## Reporting
Report suspected vulnerabilities privately to the project owner before public disclosure. Do not include credentials, private keys or personal file content in reports.

## Safe operation
Maintain an independent backup. Do not treat this alpha build as the only copy of important data. Never expose a DyFile library directory to an untrusted user or network share.

## Proprietary access and use

DyFile is a private, proprietary Dyer-Tech project. Public use, public deployment, distribution, commercial operation, sublicensing, or derivative use is not authorized unless the recipient has both a valid DYID IP License Number issued or recognized by Matt Dyer / Dyer-Tech and separate written permission or a license instrument signed by Matt Dyer defining the scope. Repository access is not a license. See [DT-DYFILE-IP-001](docs/IP-OWNERSHIP-AND-USE.md). Third-party components remain subject to their own license terms.
