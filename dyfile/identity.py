from __future__ import annotations

"""DyFile Build 002 identity and tenant control plane.

This is a local control-plane foundation. It does not expose a network listener.
Session tokens are opaque, stored only as SHA-256 digests, and scoped to one
tenant membership. Every authorization decision is made server-side.
"""
import hashlib
import hmac
import secrets
import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from .core import _db, _schema

SCHEMA_VERSION = 2
SESSION_TTL_SECONDS = 8 * 60 * 60
INVITE_TTL_SECONDS = 24 * 60 * 60
PASSWORD_N = 2**15
PASSWORD_R = 8
PASSWORD_P = 1

class IdentityError(Exception):
    """Base class for identity and authorization failures."""

class InvalidCredentials(IdentityError):
    """Credentials are invalid or the account is unavailable."""

class AuthorizationDenied(IdentityError):
    """The authenticated principal lacks the requested capability."""

class TenantError(IdentityError):
    """Tenant or membership operation is invalid."""

@dataclass(frozen=True)
class Principal:
    tenant_id: str
    user_id: str
    email: str
    role: str
    session_id: str
    expires_at: int

ROLE_PERMISSIONS = {
    "tenant_owner": frozenset({"tenant:read", "tenant:manage", "members:manage", "files:read", "files:write", "files:delete", "files:export", "audit:read", "security:manage", "integrations:manage"}),
    "tenant_admin": frozenset({"tenant:read", "members:manage", "files:read", "files:write", "files:delete", "files:export", "audit:read", "integrations:manage"}),
    "security_admin": frozenset({"tenant:read", "files:read", "audit:read", "security:manage"}),
    "editor": frozenset({"tenant:read", "files:read", "files:write", "files:export"}),
    "contributor": frozenset({"tenant:read", "files:read", "files:write"}),
    "viewer": frozenset({"tenant:read", "files:read"}),
    "auditor": frozenset({"tenant:read", "files:read", "audit:read"}),
}
VALID_ROLES = frozenset(ROLE_PERMISSIONS)

def _now() -> int:
    return int(time.time())

def _normalize_email(email: str) -> str:
    value = email.strip().casefold()
    if len(value) > 254 or value.count("@") != 1:
        raise ValueError("A valid email address is required.")
    local, domain = value.split("@")
    if not local or not domain or "." not in domain or any(ch.isspace() for ch in value):
        raise ValueError("A valid email address is required.")
    return value

def _password_hash(password: str, salt: bytes) -> bytes:
    if len(password) < 14:
        raise ValueError("Passphrases must contain at least 14 characters.")
    if len(password.encode("utf-8")) > 1024:
        raise ValueError("Passphrase is too long.")
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=PASSWORD_N,
                           r=PASSWORD_R, p=PASSWORD_P, dklen=32,\n                           maxmem=128 * 1024 * 1024)

def _open(root: str | Path) -> sqlite3.Connection:
    path = Path(root).expanduser().resolve()
    if not (path / "dyfile.sqlite3").exists():
        raise TenantError("DyFile library is not initialized.")
    conn = _db(path)
    _schema(conn)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS dyfile_schema (
        version INTEGER PRIMARY KEY,
        applied_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS tenants (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 120),
        status TEXT NOT NULL CHECK(status IN ('active','suspended','closed')),
        quota_bytes INTEGER NOT NULL CHECK(quota_bytes >= 0),
        created_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        email TEXT NOT NULL COLLATE NOCASE UNIQUE,
        password_salt BLOB NOT NULL,
        password_hash BLOB NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('active','disabled')),
        failed_logins INTEGER NOT NULL DEFAULT 0,
        locked_until INTEGER NOT NULL DEFAULT 0,
        created_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS memberships (
        tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
        role TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('active','revoked')),
        created_at INTEGER NOT NULL,
        PRIMARY KEY(tenant_id,user_id)
    );
    CREATE INDEX IF NOT EXISTS memberships_user_idx ON memberships(user_id,status);
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        token_digest BLOB NOT NULL UNIQUE,
        tenant_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        expires_at INTEGER NOT NULL,
        revoked_at INTEGER,
        FOREIGN KEY(tenant_id,user_id) REFERENCES memberships(tenant_id,user_id)
    );
    CREATE INDEX IF NOT EXISTS sessions_expiry_idx ON sessions(expires_at);
    CREATE TABLE IF NOT EXISTS invitations (
        id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
        email TEXT NOT NULL COLLATE NOCASE,
        role TEXT NOT NULL,
        token_digest BLOB NOT NULL UNIQUE,
        created_by TEXT NOT NULL REFERENCES users(id),
        created_at INTEGER NOT NULL,
        expires_at INTEGER NOT NULL,
        consumed_at INTEGER
    );
    CREATE TABLE IF NOT EXISTS tenant_usage (
        tenant_id TEXT PRIMARY KEY REFERENCES tenants(id) ON DELETE RESTRICT,
        stored_bytes INTEGER NOT NULL DEFAULT 0 CHECK(stored_bytes >= 0),
        asset_count INTEGER NOT NULL DEFAULT 0 CHECK(asset_count >= 0),
        updated_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS tenant_audit (
        seq INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
        actor_id TEXT,
        event TEXT NOT NULL,
        target_id TEXT,
        payload TEXT NOT NULL,
        created_at INTEGER NOT NULL
    );
    """)
    conn.execute("INSERT OR IGNORE INTO dyfile_schema(version,applied_at) VALUES(?,?)",
                 (SCHEMA_VERSION, _now()))
    conn.commit()
    return conn

def _audit(conn: sqlite3.Connection, tenant_id: str, actor_id: str | None,
           event: str, target_id: str | None, payload: str = "{}") -> None:
    conn.execute(
        "INSERT INTO tenant_audit(tenant_id,actor_id,event,target_id,payload,created_at) VALUES(?,?,?,?,?,?)",
        (tenant_id, actor_id, event, target_id, payload, _now()),
    )

def bootstrap_owner(root: str | Path, tenant_name: str, email: str,
                    password: str, quota_bytes: int = 10 * 1024**3) -> tuple[str, str]:
    """Create the first tenant and its owner; callable only once per library."""
    if not tenant_name.strip() or len(tenant_name.strip()) > 120:
        raise ValueError("Tenant name must contain 1–120 characters.")
    if quota_bytes < 0:
        raise ValueError("Quota cannot be negative.")
    normalized = _normalize_email(email)
    salt = secrets.token_bytes(16)
    digest = _password_hash(password, salt)
    conn = _open(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM tenants LIMIT 1").fetchone():
            raise TenantError("An owner tenant already exists; use an invitation to add members.")
        if conn.execute("SELECT 1 FROM users WHERE email=?", (normalized,)).fetchone():
            raise TenantError("An account with this email already exists.")
        tenant_id, user_id, now = uuid.uuid4().hex, uuid.uuid4().hex, _now()
        conn.execute("INSERT INTO tenants VALUES(?,?, 'active', ?, ?)",
                     (tenant_id, tenant_name.strip(), quota_bytes, now))
        conn.execute("INSERT INTO users VALUES(?,?,?,?, 'active',0,0,?)",
                     (user_id, normalized, salt, digest, now))
        conn.execute("INSERT INTO memberships VALUES(?,?, 'tenant_owner','active',?)",
                     (tenant_id, user_id, now))
        conn.execute("INSERT INTO tenant_usage VALUES(?,0,0,?)", (tenant_id, now))
        _audit(conn, tenant_id, user_id, "tenant.created", tenant_id)
        conn.commit()
        return tenant_id, user_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_tenant(root: str | Path, owner_token: str, tenant_name: str,
                  quota_bytes: int = 10 * 1024**3) -> str:
    """Create an additional tenant owned by the authenticated tenant owner."""
    principal = authorize(root, owner_token, "tenant:manage")
    name = tenant_name.strip()
    if not name or len(name) > 120:
        raise ValueError("Tenant name must contain 1–120 characters.")
    if quota_bytes < 0:
        raise ValueError("Quota cannot be negative.")
    tenant_id, now = uuid.uuid4().hex, _now()
    conn = _open(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT INTO tenants VALUES(?,?, 'active', ?, ?)",
                     (tenant_id, name, quota_bytes, now))
        conn.execute("INSERT INTO memberships VALUES(?,?, 'tenant_owner','active',?)",
                     (tenant_id, principal.user_id, now))
        conn.execute("INSERT INTO tenant_usage VALUES(?,0,0,?)", (tenant_id, now))
        _audit(conn, tenant_id, principal.user_id, "tenant.created", tenant_id,
               '{"created_by_tenant":"' + principal.tenant_id + '"}')
        conn.commit()
        return tenant_id
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


def authenticate(root: str | Path, tenant_id: str, email: str,
                 password: str, ttl_seconds: int = SESSION_TTL_SECONDS) -> str:
    """Authenticate one user in one tenant and return a one-time opaque token."""
    normalized = _normalize_email(email)
    if ttl_seconds < 60 or ttl_seconds > 7 * 24 * 60 * 60:
        raise ValueError("Session lifetime must be between 60 seconds and 7 days.")
    conn = _open(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT u.* FROM users u
            JOIN memberships m ON m.user_id=u.id
            JOIN tenants t ON t.id=m.tenant_id
            WHERE u.email=? AND m.tenant_id=? AND m.status='active'
              AND t.status='active'
        """, (normalized, tenant_id)).fetchone()
        now = _now()
        if row is None or row["status"] != "active" or row["locked_until"] > now:
            raise InvalidCredentials("Invalid credentials or account unavailable.")
        try:
            candidate = _password_hash(password, row["password_salt"])
        except ValueError:
            candidate = b"\x00" * 32
        if not hmac.compare_digest(candidate, row["password_hash"]):
            failures = row["failed_logins"] + 1
            lock_until = now + min(900, 2 ** min(failures, 9)) if failures >= 5 else 0
            conn.execute("UPDATE users SET failed_logins=?,locked_until=? WHERE id=?",
                         (failures, lock_until, row["id"]))
            conn.commit()
            raise InvalidCredentials("Invalid credentials or account unavailable.")
        conn.execute("UPDATE users SET failed_logins=0,locked_until=0 WHERE id=?", (row["id"],))
        token = secrets.token_urlsafe(32)
        session_id, expires = uuid.uuid4().hex, now + ttl_seconds
        conn.execute("INSERT INTO sessions VALUES(?,?,?,?,?,?,NULL)",
                     (session_id, hashlib.sha256(token.encode()).digest(),
                      tenant_id, row["id"], now, expires))
        _audit(conn, tenant_id, row["id"], "session.created", session_id)
        conn.commit()
        return token
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()

def authorize(root: str | Path, token: str, permission: str | None = None) -> Principal:
    if not token or len(token) > 256:
        raise InvalidCredentials("Session is invalid or expired.")
    digest = hashlib.sha256(token.encode()).digest()
    conn = _open(root)
    try:
        row = conn.execute("""
            SELECT s.id AS session_id,s.expires_at,u.id AS user_id,u.email,
                   m.tenant_id,m.role,t.status AS tenant_status
            FROM sessions s
            JOIN memberships m ON m.tenant_id=s.tenant_id AND m.user_id=s.user_id
            JOIN users u ON u.id=s.user_id
            JOIN tenants t ON t.id=s.tenant_id
            WHERE s.token_digest=? AND s.revoked_at IS NULL
              AND m.status='active' AND u.status='active'
        """, (digest,)).fetchone()
        if row is None or row["expires_at"] <= _now() or row["tenant_status"] != "active":
            raise InvalidCredentials("Session is invalid or expired.")
        principal = Principal(row["tenant_id"], row["user_id"], row["email"],
                              row["role"], row["session_id"], row["expires_at"])
        if permission and permission not in ROLE_PERMISSIONS.get(principal.role, frozenset()):
            raise AuthorizationDenied("The requested operation is not permitted.")
        return principal
    finally:
        conn.close()

def revoke_session(root: str | Path, token: str) -> None:
    conn = _open(root)
    try:
        conn.execute("UPDATE sessions SET revoked_at=? WHERE token_digest=? AND revoked_at IS NULL",
                     (_now(), hashlib.sha256(token.encode()).digest()))
        conn.commit()
    finally:
        conn.close()

def create_invitation(root: str | Path, owner_token: str, email: str,
                      role: str, ttl_seconds: int = INVITE_TTL_SECONDS) -> str:
    principal = authorize(root, owner_token, "members:manage")
    if role not in VALID_ROLES or role == "tenant_owner":
        raise ValueError("Invitation role is not assignable.")
    normalized = _normalize_email(email)
    if ttl_seconds < 300 or ttl_seconds > 7 * 24 * 60 * 60:
        raise ValueError("Invitation lifetime must be between 5 minutes and 7 days.")
    token = secrets.token_urlsafe(32)
    conn = _open(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""
            INSERT INTO invitations VALUES(?,?,?,?,?,?,?, ?,NULL)
        """, (uuid.uuid4().hex, principal.tenant_id, normalized, role,
              hashlib.sha256(token.encode()).digest(), principal.user_id,
              _now(), _now() + ttl_seconds))
        _audit(conn, principal.tenant_id, principal.user_id, "member.invited", normalized,
               '{"role":"' + role + '"}')
        conn.commit()
        return token
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def accept_invitation(root: str | Path, invitation_token: str,
                      password: str) -> tuple[str, str]:
    """Consume an invitation and create or attach the invited identity."""
    token_digest = hashlib.sha256(invitation_token.encode()).digest()
    conn = _open(root)
    try:
        invitation = conn.execute("""
            SELECT * FROM invitations WHERE token_digest=? AND consumed_at IS NULL
              AND expires_at>?
        """, (token_digest, _now())).fetchone()
        if invitation is None:
            raise TenantError("Invitation is invalid, expired, or already used.")
        # Perform the intentionally expensive password KDF before taking the
        # write lock, then re-check the invitation inside the transaction.
        salt = secrets.token_bytes(16)
        password_digest = _password_hash(password, salt)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT * FROM invitations WHERE id=? AND token_digest=?
              AND consumed_at IS NULL AND expires_at>?
        """, (invitation["id"], token_digest, _now())).fetchone()
        if row is None:
            raise TenantError("Invitation is invalid, expired, or already used.")
        user = conn.execute("SELECT * FROM users WHERE email=?", (row["email"],)).fetchone()
        now = _now()
        if user is None:
            user_id = uuid.uuid4().hex
            conn.execute("INSERT INTO users VALUES(?,?,?,?, 'active',0,0,?)",
                         (user_id, row["email"], salt, password_digest, now))
        else:
            if user["status"] != "active":
                raise TenantError("This account is disabled.")
            user_id = user["id"]
        existing = conn.execute("SELECT 1 FROM memberships WHERE tenant_id=? AND user_id=?",
                                (row["tenant_id"], user_id)).fetchone()
        if existing:
            raise TenantError("This user already belongs to the tenant.")
        conn.execute("INSERT INTO memberships VALUES(?,?,?,'active',?)",
                     (row["tenant_id"], user_id, row["role"], now))
        conn.execute("UPDATE invitations SET consumed_at=? WHERE id=?", (now, row["id"]))
        _audit(conn, row["tenant_id"], user_id, "member.joined", user_id,
               '{"role":"' + row["role"] + '"}')
        conn.commit()
        return row["tenant_id"], user_id
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()

def revoke_membership(root: str | Path, owner_token: str, user_id: str) -> None:
    principal = authorize(root, owner_token, "members:manage")
    if user_id == principal.user_id:
        raise TenantError("The current owner cannot revoke their own membership.")
    conn = _open(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        target = conn.execute(
            "SELECT role FROM memberships WHERE tenant_id=? AND user_id=? AND status='active'",
            (principal.tenant_id, user_id)).fetchone()
        if target is None:
            raise TenantError("Active membership not found.")
        if target["role"] == "tenant_owner":
            raise TenantError("Ownership transfer must be a separate verified operation.")
        conn.execute("UPDATE memberships SET status='revoked' WHERE tenant_id=? AND user_id=?",
                     (principal.tenant_id, user_id))
        conn.execute("UPDATE sessions SET revoked_at=? WHERE tenant_id=? AND user_id=? AND revoked_at IS NULL",
                     (_now(), principal.tenant_id, user_id))
        _audit(conn, principal.tenant_id, principal.user_id, "member.revoked", user_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def tenant_summary(root: str | Path, token: str) -> dict:
    principal = authorize(root, token, "tenant:read")
    conn = _open(root)
    try:
        row = conn.execute("""
            SELECT t.id,t.name,t.status,t.quota_bytes,u.stored_bytes,u.asset_count
            FROM tenants t JOIN tenant_usage u ON u.tenant_id=t.id WHERE t.id=?
        """, (principal.tenant_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()
