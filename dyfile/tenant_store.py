from __future__ import annotations

"""Tenant-isolated encrypted data plane.

All tenant identifiers are derived from an authenticated session. Public
operations accept a session token, never a caller-selected tenant identifier.
Legacy Build 001 assets remain untouched and are not implicitly migrated.
"""

import hashlib
import hmac
import os
import shutil
import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from .core import (
    CHUNK, HEADER, MAGIC, VERSION, _audit, _db, _decrypt, _json,
    _objkey, _stat_sig, _unlock, AuthenticationError, DyFileError,
    SourceChangedError,
)
from .identity import authorize

@dataclass(frozen=True)
class TenantAsset:
    asset_id: str
    object_id: str
    name: str
    size: int
    imported_at: int

class TenantStorageError(DyFileError):
    pass

class TenantQuotaExceeded(TenantStorageError):
    pass

class TenantImportInProgress(TenantStorageError):
    pass


def _tenant_key(master_key: bytes, tenant_id: str) -> bytes:
    try:
        tenant_bytes = bytes.fromhex(tenant_id)
    except ValueError as exc:
        raise TenantStorageError("Invalid authenticated tenant identity.") from exc
    if len(tenant_bytes) != 16:
        raise TenantStorageError("Invalid authenticated tenant identity.")
    return hmac.new(master_key, b"DyFile tenant data key v1\\x00" + tenant_bytes,
                    hashlib.sha256).digest()


def _metadata_key(tenant_key: bytes) -> bytes:
    return hmac.new(tenant_key, b"DyFile tenant metadata key v1\\x00",
                    hashlib.sha256).digest()


def _seal_name(tenant_key: bytes, tenant_id: str, asset_id: str, name: str) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(12)
    aad = bytes.fromhex(tenant_id) + bytes.fromhex(asset_id) + b"asset-name-v1"
    return nonce + AESGCM(_metadata_key(tenant_key)).encrypt(nonce, name.encode("utf-8"), aad)


def _open_name(tenant_key: bytes, tenant_id: str, asset_id: str, ciphertext: bytes) -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if len(ciphertext) < 28:
        raise TenantStorageError("Encrypted asset metadata is truncated.")
    nonce, encrypted = ciphertext[:12], ciphertext[12:]
    aad = bytes.fromhex(tenant_id) + bytes.fromhex(asset_id) + b"asset-name-v1"
    try:
        return AESGCM(_metadata_key(tenant_key)).decrypt(nonce, encrypted, aad).decode("utf-8")
    except Exception as exc:
        raise TenantStorageError("Asset metadata authentication failed.") from exc


def _install_exclusive(temp: Path, target: Path) -> None:
    """Atomically publish a same-volume file without replacing an existing path."""
    try:
        os.link(temp, target)
        temp.unlink()
        return
    except FileExistsError:
        raise TenantStorageError("Destination already exists.")
    except OSError:
        # Filesystems without hard-link support use an exclusive-create copy.
        descriptor = None
        try:
            descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as output, temp.open("rb") as source:
                descriptor = None
                shutil.copyfileobj(source, output, length=1024 * 1024)
                output.flush()
                os.fsync(output.fileno())
            temp.unlink()
        except Exception:
            if descriptor is not None:
                os.close(descriptor)
            try:
                target.unlink()
            except FileNotFoundError:
                pass
            raise


def _tenant_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS tenant_objects (
        tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
        object_id TEXT NOT NULL CHECK(length(object_id)=64),
        path TEXT NOT NULL,
        size INTEGER NOT NULL CHECK(size>=0),
        created_at INTEGER NOT NULL,
        verified_at INTEGER,
        PRIMARY KEY(tenant_id,object_id),
        UNIQUE(tenant_id,path)
    );
    CREATE TABLE IF NOT EXISTS tenant_assets (
        tenant_id TEXT NOT NULL,
        asset_id TEXT NOT NULL,
        object_id TEXT NOT NULL,
        name_cipher BLOB NOT NULL,
        created_at INTEGER NOT NULL,
        PRIMARY KEY(tenant_id,asset_id),
        FOREIGN KEY(tenant_id,object_id)
            REFERENCES tenant_objects(tenant_id,object_id) ON DELETE RESTRICT
    );
    CREATE INDEX IF NOT EXISTS tenant_assets_name_idx
        ON tenant_assets(tenant_id,name COLLATE NOCASE);
    CREATE TABLE IF NOT EXISTS tenant_reservations (
        tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
        object_id TEXT NOT NULL CHECK(length(object_id)=64),
        reserved_bytes INTEGER NOT NULL CHECK(reserved_bytes>=0),
        created_at INTEGER NOT NULL,
        PRIMARY KEY(tenant_id,object_id)
    );
    """)
    conn.commit()


def _asset(row: sqlite3.Row) -> TenantAsset:
    return TenantAsset(row["asset_id"], row["object_id"], row["name"],
                       row["size"], row["created_at"])


def tenant_import_file(root: str | Path, session_token: str, source: str | Path,
                       password: str) -> TenantAsset:
    """Copy-import a file into the caller's authenticated tenant partition."""
    principal = authorize(root, session_token, "files:write")
    src = Path(source).expanduser().resolve(strict=True)
    if not src.is_file():
        raise TenantStorageError("Source must be a regular file.")
    before = _stat_sig(src)
    digest = hashlib.sha256()
    size = 0
    with src.open("rb") as stream:
        while block := stream.read(CHUNK):
            digest.update(block)
            size += len(block)
    if _stat_sig(src) != before or size != before[0]:
        raise SourceChangedError("Source changed while hashing.")
    object_id = digest.hexdigest()
    root_path = Path(root).expanduser().resolve()
    conn, master = _unlock(root_path, password)
    tenant_key = _tenant_key(master, principal.tenant_id)
    tenant_root = root_path / "tenants" / principal.tenant_id
    object_dir = tenant_root / "objects" / object_id[:2]
    destination = object_dir / (object_id + ".dyobj")
    reserved = False
    try:
        _tenant_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        tenant = conn.execute(
            "SELECT t.status,t.quota_bytes,u.stored_bytes,u.asset_count "
            "FROM tenants t JOIN tenant_usage u ON u.tenant_id=t.id WHERE t.id=?",
            (principal.tenant_id,),
        ).fetchone()
        if tenant is None or tenant["status"] != "active":
            raise TenantStorageError("Tenant is not active.")
        existing = conn.execute(
            "SELECT 1 FROM tenant_objects WHERE tenant_id=? AND object_id=?",
            (principal.tenant_id, object_id),
        ).fetchone()
        if existing is None:
            if shutil.disk_usage(root_path).free < size + 64 * 1024 * 1024:
                raise TenantStorageError("Insufficient free disk space for a safe import.")
            pending = conn.execute(
                "SELECT COALESCE(SUM(reserved_bytes),0) AS total FROM tenant_reservations WHERE tenant_id=?",
                (principal.tenant_id,),
            ).fetchone()["total"]
            if tenant["stored_bytes"] + pending + size > tenant["quota_bytes"]:
                raise TenantQuotaExceeded("Tenant storage quota would be exceeded.")
            try:
                conn.execute(
                    "INSERT INTO tenant_reservations VALUES(?,?,?,?)",
                    (principal.tenant_id, object_id, size, int(time.time())),
                )
            except sqlite3.IntegrityError as exc:
                raise TenantImportInProgress("This tenant object is already being imported.") from exc
            reserved = True
        conn.commit()

        if reserved:
            object_dir.mkdir(parents=True, exist_ok=True)
            temp = destination.with_name(destination.name + "." + uuid.uuid4().hex + ".tmp")
            prefix = os.urandom(8)
            count = (size + CHUNK - 1) // CHUNK
            aes_key = _objkey(tenant_key, object_id)
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            aes = AESGCM(aes_key)
            check = hashlib.sha256()
            total = 0
            try:
                with src.open("rb") as inp, temp.open("xb") as out:
                    out.write(HEADER.pack(MAGIC, VERSION, size, CHUNK, prefix))
                    index = 0
                    while block := inp.read(CHUNK):
                        check.update(block)
                        total += len(block)
                        nonce = prefix + index.to_bytes(4, "big")
                        aad = bytes.fromhex(object_id) + index.to_bytes(4, "big") + count.to_bytes(4, "big")
                        out.write(aes.encrypt(nonce, block, aad))
                        index += 1
                    out.flush()
                    os.fsync(out.fileno())
                if total != size or check.hexdigest() != object_id or _stat_sig(src) != before:
                    raise SourceChangedError("Source changed during tenant import.")
                if destination.exists():
                    raise TenantStorageError("An unindexed tenant object already occupies the destination.")
                _install_exclusive(temp, destination)
            finally:
                if temp.exists():
                    temp.unlink()

        relative = destination.relative_to(root_path).as_posix()
        now = int(time.time())
        asset_id = uuid.uuid4().hex
        conn.execute("BEGIN IMMEDIATE")
        if reserved:
            reservation = conn.execute(
                "SELECT reserved_bytes FROM tenant_reservations WHERE tenant_id=? AND object_id=?",
                (principal.tenant_id, object_id),
            ).fetchone()
            if reservation is None or reservation["reserved_bytes"] != size:
                raise TenantStorageError("Tenant import reservation was lost.")
            conn.execute(
                "INSERT INTO tenant_objects(tenant_id,object_id,path,size,created_at) VALUES(?,?,?,?,?)",
                (principal.tenant_id, object_id, relative, size, now),
            )
            conn.execute(
                "DELETE FROM tenant_reservations WHERE tenant_id=? AND object_id=?",
                (principal.tenant_id, object_id),
            )
            conn.execute(
                "UPDATE tenant_usage SET stored_bytes=stored_bytes+?,updated_at=? WHERE tenant_id=?",
                (size, now, principal.tenant_id),
            )
        name_cipher = _seal_name(tenant_key, principal.tenant_id, asset_id, src.name)
        conn.execute(
            "INSERT INTO tenant_assets(tenant_id,asset_id,object_id,name_cipher,created_at) VALUES(?,?,?,?,?)",
            (principal.tenant_id, asset_id, object_id, name_cipher, now),
        )
        conn.execute(
            "UPDATE tenant_usage SET asset_count=asset_count+1,updated_at=? WHERE tenant_id=?",
            (now, principal.tenant_id),
        )
        _audit(conn, "tenant.asset.imported_copy",
               {"tenant_id": principal.tenant_id, "asset_id": asset_id,
                "object_id": object_id, "size": size})
        conn.execute(
            "INSERT INTO tenant_audit(tenant_id,actor_id,event,target_id,payload,created_at) "
            "VALUES(?,?,?,?,?,?)",
            (principal.tenant_id, principal.user_id, "asset.imported_copy", asset_id,
             _json({"object_id": object_id, "size": size}).decode(), now),
        )
        conn.commit()
        return TenantAsset(asset_id, object_id, src.name, size, now)
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        if reserved:
            conn.execute(
                "DELETE FROM tenant_reservations WHERE tenant_id=? AND object_id=?",
                (principal.tenant_id, object_id),
            )
            conn.commit()
        raise
    finally:
        conn.close()


def tenant_list_assets(root: str | Path, session_token: str, password: str,
                       query: str | None = None, limit: int = 500) -> list[TenantAsset]:
    principal = authorize(root, session_token, "files:read")
    if not isinstance(limit, int) or limit < 1 or limit > 5000:
        raise ValueError("Tenant asset query limit must be between 1 and 5000.")
    if query is not None and len(query) > 256:
        raise ValueError("Search query exceeds 256 characters.")
    conn, master = _unlock(Path(root).expanduser().resolve(), password)
    try:
        _tenant_schema(conn)
        tenant_key = _tenant_key(master, principal.tenant_id)
        rows = conn.execute(
            "SELECT a.asset_id,a.object_id,a.name_cipher,o.size,a.created_at "
            "FROM tenant_assets a JOIN tenant_objects o "
            "ON o.tenant_id=a.tenant_id AND o.object_id=a.object_id "
            "WHERE a.tenant_id=? ORDER BY a.created_at DESC LIMIT 100001",
            (principal.tenant_id,),
        ).fetchall()
        if len(rows) > 100000:
            raise TenantStorageError("Tenant metadata search exceeds the bounded scan limit.")
        needle = query.casefold() if query else None
        result = []
        for row in rows:
            name = _open_name(tenant_key, principal.tenant_id, row["asset_id"], row["name_cipher"])
            if needle is None or needle in name.casefold():
                result.append(TenantAsset(row["asset_id"], row["object_id"], name,
                                          row["size"], row["created_at"]))
                if len(result) >= limit:
                    break
        return result
    finally:
        conn.close()



def tenant_export_asset(root: str | Path, session_token: str, asset_id: str,
                        destination: str | Path, password: str) -> Path:
    principal = authorize(root, session_token, "files:export")
    if len(asset_id) != 32 or any(ch not in "0123456789abcdef" for ch in asset_id):
        raise TenantStorageError("Asset not found.")
    root_path = Path(root).expanduser().resolve()
    target = Path(destination).expanduser().resolve()
    conn, master = _unlock(root_path, password)
    try:
        _tenant_schema(conn)
        row = conn.execute(
            "SELECT a.object_id,o.path,o.size FROM tenant_assets a "
            "JOIN tenant_objects o ON o.tenant_id=a.tenant_id AND o.object_id=a.object_id "
            "WHERE a.tenant_id=? AND a.asset_id=?",
            (principal.tenant_id, asset_id),
        ).fetchone()
        if row is None:
            raise TenantStorageError("Asset not found.")
        if target.exists():
            raise TenantStorageError("Export destination already exists.")
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + "." + uuid.uuid4().hex + ".tmp")
        try:
            tenant_key = _tenant_key(master, principal.tenant_id)
            with temp.open("xb") as out:
                _decrypt(root_path / row["path"], out, row["object_id"], row["size"], tenant_key)
                out.flush()
                os.fsync(out.fileno())
            _install_exclusive(temp, target)
        finally:
            if temp.exists():
                temp.unlink()
        now = int(time.time())
        _audit(conn, "tenant.asset.exported",
               {"tenant_id": principal.tenant_id, "asset_id": asset_id,
                "object_id": row["object_id"]})
        conn.execute(
            "INSERT INTO tenant_audit(tenant_id,actor_id,event,target_id,payload,created_at) "
            "VALUES(?,?,?,?,?,?)",
            (principal.tenant_id, principal.user_id, "asset.exported", asset_id,
             _json({"object_id": row["object_id"]}).decode(), now),
        )
        conn.commit()
        return target
    finally:
        conn.close()
