# DyFile local service — Build 002 vertical slice

## Purpose

This increment connects the DyView static shell to actual Build 001 library data through an authenticated local HTTP service.

## Start

Install the package and initialize a library if one does not already exist:

    py -m pip install -e ".[test]"
    dyfile --vault "$HOME/DyFileLibrary" init
    dyfile --vault "$HOME/DyFileLibrary" serve

The service prompts for the library passphrase, validates it before opening the listener, binds only to 127.0.0.1, and prints a one-time random bearer token. Open http://127.0.0.1:8741 on the same device and select Connect local service. Paste the token from the terminal.

The token is held in browser sessionStorage for the current tab. It is not put in a URL. Stopping the service revokes the token. Do not share terminal output or the token.

## Exposed API

| Route | Authentication | Behavior |
|---|---|---|
| GET /health | None | Non-sensitive liveness response |
| GET /v1/assets | Bearer token | Reads up to 500 actual managed assets |\n| POST /v1/import | Bearer token + same-origin browser check | Streams one file up to 256 MiB into staging, then copy-imports it |\n| GET /v1/assets/{asset_id}/export | Bearer token | Authenticates and verifies the object before streaming a decrypted export |
| GET /v1/assets?q=<name> | Bearer token | Filename filtering through the local catalog |
| GET /v1/status | Bearer token | Actual local library and disk status |
| GET /v1/audit/verify | Bearer token | Verifies the current audit chain |

The service rejects non-loopback bind addresses, validates the Host header, does not enable CORS, applies no-store to API responses, bounds upload size and request targets, rejects unsafe filenames and cross-origin browser writes, and exposes only import/export mutations. It serves only the four known local DyView assets.

## Explicit limitations

- This is a single-library local service, not tenant-authorized storage.
- Import and export are now available through authenticated local routes. Rename, move, delete, collections, device pairing and synchronization are not exposed through HTTP. Imports are capped at 256 MiB per file and require at least 256 MiB of free space beyond the incoming payload. Uploads are staged and cleaned up; source files selected in the browser are never moved or deleted. Exports are decrypted only after object authentication and are written to a temporary staging directory that is removed after transfer.
- It uses loopback HTTP, not a network transport. The bearer token protects the local API but does not provide TLS for a remote device.
- Filename filtering is not semantic or full-text search.
- The current database metadata is not encrypted.
- No Windows ARM64 or Galaxy A16 hardware validation is claimed.

Do not bind this service to a LAN address or expose it through a tunnel. Multi-user service access remains blocked until tenant-isolated storage and an authenticated network protocol are implemented and tested.
