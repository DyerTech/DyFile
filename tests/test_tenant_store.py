import pytest

from dyfile.core import initialize
from dyfile.identity import (
    InvalidCredentials, authenticate, bootstrap_owner, create_tenant,
)
from dyfile.tenant_store import (
    TenantQuotaExceeded, TenantStorageError, tenant_export_asset,
    tenant_import_file, tenant_list_assets,
)

LIBRARY_PASSWORD = "Correct-Horse-Battery-Staple-2026!"
USER_PASSWORD = "A-Different-Strong-Passphrase-2026!"


@pytest.fixture
def tenant_fixture(tmp_path):
    root = tmp_path / "library"
    initialize(root, LIBRARY_PASSWORD)
    tenant_a, user_id = bootstrap_owner(
        root, "Tenant A", "owner@example.test", USER_PASSWORD, quota_bytes=1024 * 1024
    )
    token_a = authenticate(root, tenant_a, "owner@example.test", USER_PASSWORD)
    tenant_b = create_tenant(root, token_a, "Tenant B", quota_bytes=1024 * 1024)
    token_b = authenticate(root, tenant_b, "owner@example.test", USER_PASSWORD)
    return root, tenant_a, token_a, tenant_b, token_b


def test_tenant_storage_isolation_and_tenant_separated_ciphertext(tenant_fixture, tmp_path):
    root, tenant_a, token_a, tenant_b, token_b = tenant_fixture
    source = tmp_path / "specification.txt"
    source.write_bytes(b"same exact content for two separate tenants")
    a = tenant_import_file(root, token_a, source, LIBRARY_PASSWORD)
    b = tenant_import_file(root, token_b, source, LIBRARY_PASSWORD)

    assert a.object_id == b.object_id
    assert tenant_list_assets(root, token_a, LIBRARY_PASSWORD)[0].asset_id == a.asset_id
    assert tenant_list_assets(root, token_b, LIBRARY_PASSWORD)[0].asset_id == b.asset_id

    path_a = root / "tenants" / tenant_a / "objects" / a.object_id[:2] / (a.object_id + ".dyobj")
    path_b = root / "tenants" / tenant_b / "objects" / b.object_id[:2] / (b.object_id + ".dyobj")
    assert path_a != path_b
    assert path_a.read_bytes() != path_b.read_bytes()
    import sqlite3
    connection = sqlite3.connect(root / "dyfile.sqlite3")
    try:
        encrypted_names = connection.execute(
            "SELECT name_cipher FROM tenant_assets WHERE tenant_id=?", (tenant_a,)
        ).fetchall()
        assert encrypted_names and b"specification.txt" not in encrypted_names[0][0]
    finally:
        connection.close()
    assert tenant_list_assets(root, token_a, LIBRARY_PASSWORD, query="specification")[0].name == "specification.txt"
    assert source.read_bytes() == b"same exact content for two separate tenants"


def test_cross_tenant_asset_id_cannot_be_exported(tenant_fixture, tmp_path):
    root, tenant_a, token_a, tenant_b, token_b = tenant_fixture
    source = tmp_path / "private.txt"
    source.write_text("tenant A secret", encoding="utf-8")
    asset = tenant_import_file(root, token_a, source, LIBRARY_PASSWORD)
    target = tmp_path / "stolen.txt"

    with pytest.raises(TenantStorageError):
        tenant_export_asset(root, token_b, asset.asset_id, target, LIBRARY_PASSWORD)
    assert not target.exists()
    assert tenant_list_assets(root, token_b, LIBRARY_PASSWORD) == []


def test_tenant_quota_is_enforced_before_object_commit(tmp_path):
    root = tmp_path / "library"
    initialize(root, LIBRARY_PASSWORD)
    tenant_id, _ = bootstrap_owner(
        root, "Small Tenant", "small@example.test", USER_PASSWORD, quota_bytes=4
    )
    token = authenticate(root, tenant_id, "small@example.test", USER_PASSWORD)
    source = tmp_path / "too-large.bin"
    source.write_bytes(b"five!")
    with pytest.raises(TenantQuotaExceeded):
        tenant_import_file(root, token, source, LIBRARY_PASSWORD)
    assert tenant_list_assets(root, token, LIBRARY_PASSWORD) == []


def test_revoked_or_invalid_session_cannot_access_tenant_store(tenant_fixture, tmp_path):
    root, _, _, tenant_b, token_b = tenant_fixture
    with pytest.raises(InvalidCredentials):
        tenant_list_assets(root, "invalid-session-token", LIBRARY_PASSWORD)


def test_tenant_export_round_trip_and_no_overwrite(tenant_fixture, tmp_path):
    root, _, token_a, _, _ = tenant_fixture
    source = tmp_path / "owned-file.txt"
    source.write_bytes(b"tenant encrypted round trip")
    asset = tenant_import_file(root, token_a, source, LIBRARY_PASSWORD)
    destination = tmp_path / "restored.txt"
    tenant_export_asset(root, token_a, asset.asset_id, destination, LIBRARY_PASSWORD)
    assert destination.read_bytes() == source.read_bytes()
    with pytest.raises(TenantStorageError):
        tenant_export_asset(root, token_a, asset.asset_id, destination, LIBRARY_PASSWORD)
    assert destination.read_bytes() == source.read_bytes()
