import argparse, getpass, json, os, sys
from pathlib import Path
from .core import DyFileError, initialize, import_file, list_assets, verify_object, export_asset, status, verify_audit
from .server import serve

def password(confirm=False):
    value=os.environ.get("DYFILE_PASSWORD")
    if value: return value
    value=getpass.getpass("DyFile passphrase: ")
    if confirm and value!=getpass.getpass("Confirm passphrase: "): raise DyFileError("Passphrases do not match.")
    return value

def main(argv=None):
    p=argparse.ArgumentParser(prog="dyfile")
    p.add_argument("--vault",default=os.environ.get("DYFILE_HOME",str(Path.home()/"DyFileLibrary")))
    s=p.add_subparsers(dest="cmd",required=True)
    i=s.add_parser("init"); i.add_argument("--name",default="DyFile Device")
    x=s.add_parser("import"); x.add_argument("source")
    l=s.add_parser("list"); l.add_argument("--search")
    v=s.add_parser("verify"); v.add_argument("object_id")
    e=s.add_parser("export"); e.add_argument("asset_id"); e.add_argument("destination"); e.add_argument("--overwrite",action="store_true")
    w=s.add_parser("serve",help="serve the authenticated local DyView workspace")
    w.add_argument("--port",type=int,default=8741)
    s.add_parser("status"); s.add_parser("audit-verify")
    a=p.parse_args(argv)
    try:
        if a.cmd=="init": initialize(a.vault,password(True)); result={"initialized":True,"vault":str(Path(a.vault).resolve())}
        elif a.cmd=="import": result=import_file(a.vault,a.source,password()).__dict__
        elif a.cmd=="list": result=[z.__dict__ for z in list_assets(a.vault,password(),a.search)]
        elif a.cmd=="verify": result={"object_id":a.object_id,"verified":verify_object(a.vault,a.object_id,password())}
        elif a.cmd=="export": result={"exported_to":str(export_asset(a.vault,a.asset_id,a.destination,password(),a.overwrite))}
        elif a.cmd=="status": result=status(a.vault,password())
        elif a.cmd=="serve":
            serve(a.vault,password(),a.port)
            return 0
        else:
            ok,n=verify_audit(a.vault,password()); result={"valid":ok,"events_checked":n}
            print(json.dumps(result,indent=2)); return 0 if ok else 2
        print(json.dumps(result,indent=2)); return 0
    except (DyFileError,OSError,ValueError) as exc:
        print(f"dyfile: {exc}",file=sys.stderr); return 2
if __name__=="__main__": raise SystemExit(main())
