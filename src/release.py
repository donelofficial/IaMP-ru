"""Build a self-contained offline Windows launcher. Only allowlisted inputs enter it."""
from pathlib import Path
import hashlib, io, os, struct, subprocess, zlib, zipfile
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


def shell_icon(name):
    """Read RT_ICON #1 as data, without executing the source application."""
    import ctypes as c
    win=c.WinDLL("kernel32",use_last_error=True)
    ptr=c.c_void_p
    def api(name,ret,*args):
        fn=getattr(win,name)
        fn.argtypes=args
        fn.restype=ret
        def call(*values):
            result=fn(*values)
            if not result:
                raise c.WinError(c.get_last_error())
            return result
        return call
    handle=api("LoadLibraryExW",ptr,c.c_wchar_p,ptr,c.c_uint)(str(p.GAME/name),None,2)
    try:
        res=api("FindResourceW",ptr,ptr,ptr,ptr)(handle,1,3)
        size=api("SizeofResource",c.c_uint,ptr,ptr)(handle,res)
        data=api("LoadResource",ptr,ptr,ptr)(handle,res)
        raw=c.string_at(api("LockResource",ptr,ptr)(data),size)
    finally:
        api("FreeLibrary",c.c_int,ptr)(handle)
    if len(raw)!=2216 or struct.unpack_from("<IIIHH",raw)!=(40,32,64,1,8):
        raise ValueError(f"Unexpected shell icon in {name}")
    return struct.pack("<HHHBBBBHHII",0,1,1,32,32,0,0,1,8,len(raw),22)+raw


def compile_launchers():
    csc=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework/v4.0.30319/csc.exe"
    subprocess.run([csc,"/nologo","/out:IconBuilder.exe",p.ROOT/"src/IconBuilder.cs"],cwd=OUT,check=True)
    for exe,source,icon,resource in (
            ("th075r.exe","Launcher.cs","th075.exe","payload.bin,patch"),
            ("Launcher.exe","Settings.cs","config.exe",str(p.ROOT/"config/ru075.ini")+",defaults")):
        ico=OUT/(exe+".ico")
        if exe=="th075r.exe":
            base=OUT/"base.ico"
            base.write_bytes(shell_icon(icon))
            subprocess.run([OUT/"IconBuilder.exe",base,ico],cwd=OUT,check=True)
        else:
            ico.write_bytes(shell_icon(icon))
        subprocess.run([csc,"/nologo","/optimize+","/target:winexe","/platform:x86",
                        "/codepage:65001","/out:"+exe,"/win32icon:"+ico.name,"/resource:"+resource,
                        p.ROOT/"src"/source],cwd=OUT,check=True)


def build():
    verify_config()
    OUT.mkdir(exist_ok=True)
    data=OUT/"payload.bin"
    with io.BytesIO() as file:
        checksum=hashlib.sha256()
        codec=zlib.compressobj(9,wbits=-15)
        def put(b):
            checksum.update(b)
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
        compressed=file.getvalue()
    temp=data.with_suffix(".tmp")
    temp.write_bytes(compressed)
    if temp.read_bytes()!=compressed or hashlib.sha256(zlib.decompress(compressed,-15)).digest()!=checksum.digest():
        raise ValueError("Patch data corrupted during build")
    temp.replace(data)
    compile_launchers()
    if compressed not in (OUT/"th075r.exe").read_bytes():
        raise ValueError("Embedded patch data differs from validated input")
    archive=OUT/"IaMP-ru.zip"
    temp=archive.with_suffix(".tmp")
    with zipfile.ZipFile(temp,"w",zipfile.ZIP_DEFLATED) as z:
        z.write(OUT/"th075r.exe","th075r.exe")
        z.write(OUT/"Launcher.exe","Launcher.exe")
        for doc in DOCS:
            z.write(p.ROOT/doc,"IaMP-docs/"+doc)
    with zipfile.ZipFile(temp) as z:
        expected=["th075r.exe","Launcher.exe"]+["IaMP-docs/"+name for name in DOCS]
        if z.namelist()!=expected or z.testzip() is not None:
            raise ValueError("Invalid player package")
        for exe in expected[:2]:
            if z.read(exe)!=(OUT/exe).read_bytes():
                raise ValueError("Executable changed in archive: "+exe)
    temp.replace(archive)
    digest=hashlib.sha256((OUT/"IaMP-ru.zip").read_bytes()).hexdigest()
    (OUT/"SHA256SUMS.txt").write_text(digest+"  IaMP-ru.zip\n",encoding="ascii",newline="\n")
    print(data.stat().st_size,"bytes of compressed patch data")


if __name__=="__main__":
    build()
