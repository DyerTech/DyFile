from __future__ import annotations
import hashlib, hmac, json, os, secrets, shutil, sqlite3, struct, time, uuid
from pathlib import Path
from dataclasses import dataclass
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC=b"DYFILE01"; VERSION=1; CHUNK=4*1024*1024; HEADER=struct.Struct(">8sIQI8s")
class DyFileError(Exception): pass
class AuthenticationError(DyFileError): pass
class IntegrityError(DyFileError): pass
class SourceChangedError(DyFileError): pass
@dataclass(frozen=True)
class Asset:
    asset_id:str; object_id:str; name:str; size:int; imported_at:int

def _json(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def _db(root):
    c=sqlite3.connect(root/"dyfile.sqlite3"); c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON"); c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=FULL"); c.execute("PRAGMA busy_timeout=5000")
    return c
def _schema(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS objects(id TEXT PRIMARY KEY,path TEXT NOT NULL,size INTEGER NOT NULL,created INTEGER NOT NULL,verified INTEGER);
    CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY,object_id TEXT NOT NULL REFERENCES objects(id),name TEXT NOT NULL,source_path_hint TEXT NOT NULL,created INTEGER NOT NULL);
    CREATE INDEX IF NOT EXISTS assets_name_idx ON assets(name COLLATE NOCASE);
    CREATE TABLE IF NOT EXISTS tx(id TEXT PRIMARY KEY,operation TEXT NOT NULL,state TEXT NOT NULL,payload TEXT NOT NULL,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY AUTOINCREMENT,event TEXT NOT NULL,payload TEXT NOT NULL,ts INTEGER NOT NULL,prev TEXT NOT NULL,digest TEXT NOT NULL UNIQUE);
    """)
    c.commit()
def _audit(c,event,payload):
    row=c.execute("SELECT digest FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
    prev=row["digest"] if row else "0"*64; ts=time.time_ns()
    body={"event":event,"payload":payload,"ts":ts,"prev":prev}
    digest=hashlib.sha256(_json(body)).hexdigest()
    c.execute("INSERT INTO audit(event,payload,ts,prev,digest) VALUES(?,?,?,?,?)",(event,_json(payload).decode(),ts,prev,digest))
def _derive(password,salt):
    if len(password)<12: raise AuthenticationError("Passphrase must be at least 12 characters.")
    return Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(password.encode())
def initialize(vault,password):
    root=Path(vault).expanduser().resolve(); root.mkdir(parents=True,exist_ok=True)
    if (root/"dyfile.sqlite3").exists(): raise DyFileError("Library already exists.")
    (root/"objects").mkdir(exist_ok=True)
    salt=secrets.token_bytes(16); key=_derive(password,salt)
    c=_db(root); _schema(c)
    meta={"salt":salt.hex(),"verifier":hmac.new(key,b"DyFile password verifier v1",hashlib.sha256).hexdigest(),"format":str(VERSION),"created":str(int(time.time()))}
    c.executemany("INSERT INTO meta(k,v) VALUES(?,?)",meta.items())
    _audit(c,"library.initialized",{"format":VERSION}); c.commit(); c.close()
def _unlock(root,password):
    root=Path(root).expanduser().resolve()
    if not (root/"dyfile.sqlite3").exists(): raise DyFileError("Library does not exist.")
    c=_db(root); m=dict(c.execute("SELECT k,v FROM meta").fetchall())
    key=_derive(password,bytes.fromhex(m["salt"]))
    actual=hmac.new(key,b"DyFile password verifier v1",hashlib.sha256).hexdigest()
    if not hmac.compare_digest(actual,m["verifier"]): c.close(); raise AuthenticationError("Incorrect passphrase.")
    return c,key
def _objkey(master,oid): return hmac.new(master,b"DyFile object key v1"+bytes.fromhex(oid),hashlib.sha256).digest()
def _object_path(root,oid): return root/"objects"/oid[:2]/(oid+".dyobj")
def _stat_sig(p):
    s=p.stat(); return (s.st_size,s.st_mtime_ns,getattr(s,"st_ino",0))
def import_file(vault,source,password):
    src=Path(source).expanduser().resolve(strict=True)
    if not src.is_file(): raise DyFileError("Source must be a regular file.")
    before=_stat_sig(src); digest=hashlib.sha256(); size=0
    with src.open("rb") as f:
        while b:=f.read(CHUNK): digest.update(b); size+=len(b)
    if _stat_sig(src)!=before or size!=before[0]: raise SourceChangedError("Source changed while hashing.")
    oid=digest.hexdigest(); root=Path(vault).expanduser().resolve(); c,key=_unlock(root,password)
    try:
        row=c.execute("SELECT path FROM objects WHERE id=?",(oid,)).fetchone()
        if row is None:
            dest=_object_path(root,oid); dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_name(dest.name+"."+uuid.uuid4().hex+".tmp"); prefix=secrets.token_bytes(8)
            count=(size+CHUNK-1)//CHUNK; aes=AESGCM(_objkey(key,oid)); check=hashlib.sha256(); total=0
            try:
                with src.open("rb") as inp,tmp.open("xb") as out:
                    out.write(HEADER.pack(MAGIC,VERSION,size,CHUNK,prefix)); i=0
                    while plain:=inp.read(CHUNK):
                        check.update(plain); total+=len(plain)
                        nonce=prefix+i.to_bytes(4,"big"); aad=bytes.fromhex(oid)+i.to_bytes(4,"big")+count.to_bytes(4,"big")
                        out.write(aes.encrypt(nonce,plain,aad)); i+=1
                    out.flush(); os.fsync(out.fileno())
                if total!=size or check.hexdigest()!=oid or _stat_sig(src)!=before: raise SourceChangedError("Source changed during import.")
                os.replace(tmp,dest)
            finally:
                if tmp.exists(): tmp.unlink()
            rel=dest.relative_to(root).as_posix()
            c.execute("INSERT INTO objects(id,path,size,created) VALUES(?,?,?,?)",(oid,rel,size,int(time.time())))
        aid=uuid.uuid4().hex; now=int(time.time())
        c.execute("INSERT INTO assets(id,object_id,name,source_path_hint,created) VALUES(?,?,?,?,?)",(aid,oid,src.name,str(src.parent),now))
        payload={"asset_id":aid,"object_id":oid,"name":src.name,"size":size}
        c.execute("INSERT INTO tx VALUES(?,?,?,?,?)",(uuid.uuid4().hex,"copy_import","committed",_json(payload).decode(),now))
        _audit(c,"asset.imported_copy",payload); c.commit()
        return Asset(aid,oid,src.name,size,now)
    except Exception: c.rollback(); raise
    finally: c.close()
def list_assets(vault,password,query=None,limit=None):
    if limit is not None and (not isinstance(limit,int) or limit < 1 or limit > 5000):
        raise ValueError("Asset query limit must be between 1 and 5000.")
    c,key=_unlock(Path(vault),password)
    try:
        sql="SELECT a.id,a.object_id,a.name,o.size,a.created FROM assets a JOIN objects o ON o.id=a.object_id"
        args=[]
        if query:
            sql+=" WHERE a.name LIKE ? COLLATE NOCASE"
            args.append(f"%{query}%")
        sql+=" ORDER BY a.created DESC"
        if limit is not None:
            sql+=" LIMIT ?"
            args.append(limit)
        return [Asset(r["id"],r["object_id"],r["name"],r["size"],r["created"]) for r in c.execute(sql,args)]
    finally: c.close()

def _decrypt(path,out,oid,size,key):
    with path.open("rb") as f:
        raw=f.read(HEADER.size)
        if len(raw)!=HEADER.size: raise IntegrityError("Truncated object header.")
        magic,ver,total,chunk,prefix=HEADER.unpack(raw)
        if (magic,ver,total,chunk)!=(MAGIC,VERSION,size,CHUNK): raise IntegrityError("Invalid object header.")
        count=(size+chunk-1)//chunk; aes=AESGCM(_objkey(key,oid)); h=hashlib.sha256(); done=0
        for i in range(count):
            n=min(chunk,size-done); enc=f.read(n+16)
            if len(enc)!=n+16: raise IntegrityError("Truncated encrypted chunk.")
            nonce=prefix+i.to_bytes(4,"big"); aad=bytes.fromhex(oid)+i.to_bytes(4,"big")+count.to_bytes(4,"big")
            try: plain=aes.decrypt(nonce,enc,aad)
            except Exception as e: raise IntegrityError("Chunk authentication failed.") from e
            out.write(plain); h.update(plain); done+=len(plain)
        if f.read(1) or done!=size or h.hexdigest()!=oid: raise IntegrityError("Object digest/length mismatch.")
def verify_object(vault,oid,password):
    c,key=_unlock(Path(vault),password)
    try:
        row=c.execute("SELECT path,size FROM objects WHERE id=?",(oid,)).fetchone()
        if row is None: raise DyFileError("Object not found.")
        with open(os.devnull,"wb") as sink: _decrypt(Path(vault)/row["path"],sink,oid,row["size"],key)
        c.execute("UPDATE objects SET verified=? WHERE id=?",(int(time.time()),oid)); _audit(c,"object.verified",{"object_id":oid}); c.commit()
        return True
    finally: c.close()
def export_asset(vault,asset_id,destination,password,overwrite=False):
    root=Path(vault).expanduser().resolve(); target=Path(destination).expanduser().resolve(); c,key=_unlock(root,password)
    try:
        row=c.execute("SELECT a.object_id,o.path,o.size FROM assets a JOIN objects o ON o.id=a.object_id WHERE a.id=?",(asset_id,)).fetchone()
        if row is None: raise DyFileError("Asset not found.")
        if target.exists() and not overwrite: raise DyFileError("Destination exists; explicit overwrite required.")
        target.parent.mkdir(parents=True,exist_ok=True); tmp=target.with_name(target.name+"."+uuid.uuid4().hex+".tmp")
        try:
            with tmp.open("xb") as out: _decrypt(root/row["path"],out,row["object_id"],row["size"],key); out.flush(); os.fsync(out.fileno())
            os.replace(tmp,target)
        finally:
            if tmp.exists(): tmp.unlink()
        _audit(c,"asset.exported",{"asset_id":asset_id,"object_id":row["object_id"]}); c.commit()
        return target
    finally: c.close()
def status(vault,password):
    root=Path(vault).expanduser().resolve(); c,key=_unlock(root,password)
    try:
        a=c.execute("SELECT COUNT(*) n,COALESCE(SUM(o.size),0) b,COUNT(DISTINCT a.object_id) u FROM assets a JOIN objects o ON o.id=a.object_id").fetchone()
        d=shutil.disk_usage(root)
        return {"vault":str(root),"assets":a["n"],"unique_objects":a["u"],"logical_bytes":a["b"],"disk_free_bytes":d.free,"disk_total_bytes":d.total,"encryption":"AES-256-GCM; scrypt-derived master key; per-object derived keys","source_policy":"copy-only"}
    finally: c.close()
def verify_audit(vault,password):
    c,key=_unlock(Path(vault),password)
    try:
        prev="0"*64; count=0
        for r in c.execute("SELECT * FROM audit ORDER BY seq"):
            body={"event":r["event"],"payload":json.loads(r["payload"]),"ts":r["ts"],"prev":r["prev"]}
            expected=hashlib.sha256(_json(body)).hexdigest()
            if r["prev"]!=prev or not hmac.compare_digest(expected,r["digest"]): return False,count+1
            prev=r["digest"]; count+=1
        return True,count
    finally: c.close()
