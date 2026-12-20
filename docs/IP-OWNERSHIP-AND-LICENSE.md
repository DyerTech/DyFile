# DyFile — IP Ownership, Provenance and Authorization Standard
**Project:** DT-DYFILE  
**Product:** DyFile  
**Owner assertion:** Matt Dyer / Dyer-Tech  
**Policy:** No public-use permission without a valid DYID IP License number and a written instrument signed by Matt Dyer.

## 1. Purpose
This policy establishes the ownership notice, provenance expectations, and authorization conditions for DyFile and Dyer-Tech-owned materials. It applies to source code, binaries, build artifacts, documentation, interface designs, original protocols, product architecture, original inventions, trade secrets, and other project materials to the extent owned or controlled by Matt Dyer / Dyer-Tech.

## 2. Ownership and attribution
The project records Matt Dyer / Dyer-Tech as its originator and asserted owner. Every first-party release should retain:
- product and immutable project identifiers;
- version and release date;
- source revision and source-tree digest;
- build-artifact digests using SHA-256 or a stronger approved profile;
- dependency inventory and applicable third-party license notices;
- build provenance and release signer identity;
- the applicable DYID IP License identifier when a release is distributed to a licensee.

This repository notice records an ownership assertion. It does not replace assignments, invention disclosures, employment/contractor agreements, registrations, or other legal instruments that may be required to establish or perfect rights.

## 3. No public-use permission
Public repository visibility is not a grant of public rights. Unless expressly authorized in a signed instrument, public users receive no right to use, reproduce, modify, distribute, deploy, commercialize, sublicense, create derivative works from, or train models on Dyer-Tech-owned DyFile materials.

## 4. Mandatory license conditions
A permitted external user or organization must have:
1. a valid DYID IP License number issued by Dyer-Tech;
2. a separate written license or permission instrument signed by Matt Dyer;
3. an identified licensee legal/person identity and, where applicable, DYID;
4. the covered IP asset identifiers and product version range;
5. the exact permitted actions, deployment/device/tenant scope, term and territory;
6. express sublicensing rights if sublicensing is intended;
7. revocation, termination, audit, data-handling and return/deletion terms.

A DYID identity record establishes identity only. It does not itself confer IP rights. A license number without its corresponding signed instrument is insufficient.

## 5. Credential and enforcement requirements
When DyFile's licensing enforcement service is implemented, it must:
- validate a Dyer-Tech-issued signed credential against a pinned trust root;
- bind the grant to the licensee, covered asset, product, deployment and permissions;
- enforce parent-child scope so a child credential cannot exceed its grant;
- reject forged, altered, expired, suspended, revoked, wrong-scope or wrong-product credentials;
- support signed, bounded offline authorization where explicitly granted;
- fail closed for protected licensed functionality when authorization cannot be established;
- preserve user-owned files and unrelated device data during suspension or expiry;
- keep authorization decisions and administrative changes auditable;
- separate root-key custody, issuance, revocation and recovery authority.

No remote action may destroy a licensee's unrelated files, operating system, hardware, or personal data. Enforcement may restrict only the protected DyFile functionality and resources within the signed license scope.

## 6. Cryptographic evidence
Approved implementation profiles should use established cryptographic libraries and standards, not proprietary ciphers. SHA-256 digests provide content-integrity references; Ed25519 signatures (or an approved versioned successor profile) authenticate signed license and provenance records. Private signing keys must remain under Dyer-Tech-controlled custody and must never be embedded in client applications, public repositories, licensee credentials, or ordinary build artifacts.

A digest by itself is not a signature and does not prove ownership. Signed provenance binds a known signer to a specific record; legal title remains a matter of applicable law and supporting instruments.

## 7. Third-party components
Every dependency must be inventoried, version-pinned, and reviewed for license compatibility. Third-party components remain subject to their original licenses. DyFile's proprietary terms apply only to materials owned or controlled by Dyer-Tech and do not purport to relicense third-party materials.

## 8. Change control
Changes to ownership notices, licensing policy, trust roots, cryptographic profiles, or enforcement behavior are security-sensitive. They require reviewed changes, regression tests, signed release evidence, and an auditable change record. No license database edit alone may create, expand, or reinstate a license grant.

## 9. Current implementation status
The current repository baseline is an early encrypted-storage CLI. The full DYID credential issuance, signature verification, deployment binding, offline lease, revocation and multi-tenant enforcement service is not yet implemented. This document defines the authorization requirement; it does not claim that those runtime controls already exist.

## 10. Governing instruments
The controlling authorization is the specific DYID IP License number together with its corresponding written instrument signed by Matt Dyer. In case of conflict, mandatory law and the executed agreement govern.
