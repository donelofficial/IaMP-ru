"""Build a self-contained offline Windows launcher. Only allowlisted inputs enter it."""
from pathlib import Path
import hashlib, os, struct, subprocess, zlib, zipfile
import prepare as p
from assets import difference
from check import verify_config

OUT=p.ROOT/"dist"
BASE="repos/local/lang_ru/th075/"
ARCHIVES=("th075.dat","th075b.dat")
DOCS=("README.md","README.ru.md","notices/jansson.txt","notices/thcrap.txt",
      "notices/win32_utf8.txt","notices/zlib-ng.txt")
FILES=("bin/thcrap_loader.exe","bin/thcrap.dll","bin/jansson.dll","bin/zlib-ng.dll",
       "bin/win32_utf8.dll","bin/update.json","bin/thcrap_tasofro_075.dll",
       "config/ru.js","config/ru075.ini",
       "repos/local/base_tasofro/patch.js","repos/local/base_tasofro/th075.js",
       "repos/local/base_tasofro/th075.v1.11.js","repos/local/base_tasofro/versions.js",
       "repos/local/lang_ru/patch.js","repos/local/lang_ru/th075.js",
       "repos/local/lang_ru/th075.v1.11.js")


def payload():
    fs=dict(p.files())
    graphics={"data/"+d.relative_to(p.LANG).as_posix()+".dat" for d in p.directories()}
    keys=graphics|{"musicroom.dat"}
    for ch in p.CHARS:
        k=f"data/character/{ch}/"
        keys.update((k+ch+".sce",k+ch+".pat"))
        if k+"cardlist.dat" in fs:
            keys.add(k+"cardlist.dat")
    if len(graphics)!=105 or len(keys)!=138:
        raise ValueError("Check overlay inventory")
    for path in FILES:
        raw=(p.ROOT/path).read_bytes()
        yield path,raw,0,0,0,[(0,0,raw)]
    for key in sorted(keys):
        path,offset,size=fs[key]
        old=p.read(fs[key])
        new=(p.LANG/key).read_bytes()
        if key in graphics:
            chunks=[(a,b-a,new[x:y]) for (a,b,*_),(x,y,*_) in
                    zip(p.frames(old),p.frames(new),strict=True) if old[a:b]!=new[x:y]]
        else:
            chunks=[(0,size,new)]
        if not chunks or new==old:
            raise ValueError(key)
        yield BASE+key,new,1+ARCHIVES.index(path.name),offset,size,[
            (a,n,difference(target,old[a:a+n])) for a,n,target in chunks]


def build():
    verify_config()
    OUT.mkdir(exist_ok=True)
    data=OUT/"payload.bin"
    with data.open("wb") as file:
        codec=zlib.compressobj(9,wbits=-15)
        def put(b):
            file.write(codec.compress(b))
        put(bytes.fromhex(p.SHA))
        for name in ARCHIVES:
            with (p.GAME/name).open("rb") as f:
                put(hashlib.file_digest(f,"sha256").digest())
        for path,target,which,offset,size,parts in payload():
            put(struct.pack("<I",len(path))+path.encode("ascii"))
            put(hashlib.sha256(target).digest())
            put(struct.pack("<IIII",which,offset,size,len(parts)))
            for pos,n,delta in parts:
                put(struct.pack("<III",pos,n,len(delta))+delta)
        put(bytes(4))
        file.write(codec.flush())
    csc=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework/v4.0.30319/csc.exe"
    subprocess.run([csc,"/nologo","/optimize+","/target:winexe","/platform:x86",
                    "/codepage:65001","/out:th075r.exe","/resource:payload.bin,patch",
                    p.ROOT/"src/Launcher.cs"],cwd=OUT,check=True)
    with zipfile.ZipFile(OUT/"IaMP-ru.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.write(OUT/"th075r.exe","th075r.exe")
        for doc in DOCS:
            z.write(p.ROOT/doc,"IaMP-docs/"+doc)
    with zipfile.ZipFile(OUT/"IaMP-ru.zip") as z:
        expected=["th075r.exe"]+["IaMP-docs/"+name for name in DOCS]
        if z.namelist()!=expected or z.testzip() is not None:
            raise ValueError("Invalid player package")
    digest=hashlib.sha256((OUT/"IaMP-ru.zip").read_bytes()).hexdigest()
    (OUT/"SHA256SUMS.txt").write_text(digest+"  IaMP-ru.zip\n",encoding="ascii",newline="\n")
    print(data.stat().st_size,"bytes of compressed patch data")


if __name__=="__main__":
    build()
