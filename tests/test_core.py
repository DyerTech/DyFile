import os, pytest
from dyfile.core import initialize, import_file, list_assets, verify_object, export_asset, status, verify_audit, AuthenticationError, IntegrityError
PW="Correct-Horse-Battery-Staple-2026!"
@pytest.fixture
def vault(tmp_path):
    p=tmp_path/"library"; initialize(p,PW); return p
def test_copy_dedup_preserves_source(vault,tmp_path):
    f=tmp_path/"source.txt"; f.write_text("DyFile test")
    original=f.read_bytes(); a=import_file(vault,f,PW); b=import_file(vault,f,PW)
    assert f.read_bytes()==original and a.object_id==b.object_id
    assert len(list_assets(vault,PW))==2 and status(vault,PW)["unique_objects"]==1
def test_round_trip(vault,tmp_path):
    f=tmp_path/"in.bin"; f.write_bytes(os.urandom(120000)); a=import_file(vault,f,PW)
    out=tmp_path/"out.bin"; export_asset(vault,a.asset_id,out,PW); assert out.read_bytes()==f.read_bytes()
def test_wrong_password(vault):
    with pytest.raises(AuthenticationError): list_assets(vault,"Wrong-password-123!")
def test_verify_and_audit(vault,tmp_path):
    f=tmp_path/"a"; f.write_bytes(os.urandom(50000)); a=import_file(vault,f,PW)
    assert verify_object(vault,a.object_id,PW); ok,n=verify_audit(vault,PW); assert ok and n>=2
def test_tamper_detected(vault,tmp_path):
    f=tmp_path/"a"; f.write_text("tamper"); a=import_file(vault,f,PW)
    p=vault/"objects"/a.object_id[:2]/(a.object_id+".dyobj"); b=bytearray(p.read_bytes()); b[-1]^=1; p.write_bytes(b)
    with pytest.raises(IntegrityError): verify_object(vault,a.object_id,PW)
def test_export_no_overwrite(vault,tmp_path):
    f=tmp_path/"a"; f.write_text("a"); a=import_file(vault,f,PW); out=tmp_path/"out"; out.write_text("keep")
    with pytest.raises(Exception): export_asset(vault,a.asset_id,out,PW)
    assert out.read_text()=="keep"
