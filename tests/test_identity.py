import pytest
from dyfile.core import initialize
from dyfile.identity import (
    bootstrap_owner, create_tenant, authenticate, authorize, create_invitation,
    accept_invitation, revoke_membership, revoke_session, tenant_summary,
    AuthorizationDenied, InvalidCredentials, TenantError,
)

PASSWORD = "Build002-Strong-Passphrase-2026!"

@pytest.fixture
def library(tmp_path):
    path = tmp_path / "library"
    initialize(path, "Build001-Local-Encryption-Passphrase!")
    return path

def test_owner_bootstrap_and_tenant_scoped_session(library):
    tenant, owner = bootstrap_owner(library, "Dyer-Tech Workspace", "owner@example.com", PASSWORD)
    token = authenticate(library, tenant, "OWNER@example.com", PASSWORD)
    principal = authorize(library, token, "members:manage")
    assert principal.tenant_id == tenant
    assert principal.user_id == owner
    assert tenant_summary(library, token)["name"] == "Dyer-Tech Workspace"
    with pytest.raises(TenantError):
        bootstrap_owner(library, "Second", "other@example.com", PASSWORD)

def test_invitation_role_and_revocation(library):
    tenant, _ = bootstrap_owner(library, "Workspace", "owner@example.com", PASSWORD)
    owner_token = authenticate(library, tenant, "owner@example.com", PASSWORD)
    invitation = create_invitation(library, owner_token, "editor@example.com", "editor")
    joined_tenant, editor_id = accept_invitation(library, invitation, "Editor-Strong-Passphrase-2026!")
    assert joined_tenant == tenant
    editor_token = authenticate(library, tenant, "editor@example.com", "Editor-Strong-Passphrase-2026!")
    assert authorize(library, editor_token, "files:write").user_id == editor_id
    with pytest.raises(AuthorizationDenied):
        authorize(library, editor_token, "members:manage")
    revoke_membership(library, owner_token, editor_id)
    with pytest.raises(InvalidCredentials):
        authorize(library, editor_token)

def test_sessions_are_revocable(library):
    tenant, _ = bootstrap_owner(library, "Workspace", "owner@example.com", PASSWORD)
    token = authenticate(library, tenant, "owner@example.com", PASSWORD)
    revoke_session(library, token)
    with pytest.raises(InvalidCredentials):
        authorize(library, token)

def test_invitation_is_single_use(library):
    tenant, _ = bootstrap_owner(library, "Workspace", "owner@example.com", PASSWORD)
    owner_token = authenticate(library, tenant, "owner@example.com", PASSWORD)
    invite = create_invitation(library, owner_token, "member@example.com", "viewer")
    accept_invitation(library, invite, "Member-Strong-Passphrase-2026!")
    with pytest.raises(TenantError):
        accept_invitation(library, invite, "Member-Strong-Passphrase-2026!")

def test_wrong_tenant_authentication_fails(library):
    tenant, _ = bootstrap_owner(library, "Workspace", "owner@example.com", PASSWORD)
    with pytest.raises(InvalidCredentials):
        authenticate(library, "not-the-tenant", "owner@example.com", PASSWORD)

def test_owner_can_create_additional_isolated_tenant(library):
    first_tenant, owner_id = bootstrap_owner(library, "Primary", "owner@example.com", PASSWORD)
    owner_token = authenticate(library, first_tenant, "owner@example.com", PASSWORD)
    second_tenant = create_tenant(library, owner_token, "Separate Workspace", 1024**3)
    assert second_tenant != first_tenant
    second_token = authenticate(library, second_tenant, "owner@example.com", PASSWORD)
    second_principal = authorize(library, second_token, "tenant:read")
    assert second_principal.tenant_id == second_tenant
    assert second_principal.user_id == owner_id
    with pytest.raises(InvalidCredentials):
        authenticate(library, first_tenant, "another@example.com", PASSWORD)
