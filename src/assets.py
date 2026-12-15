"""Round-trip the translated texture inputs as differences against the user's files."""
import hashlib
import struct
import sys
import zlib
import prepare as p

DEST = p.ROOT/"assets"/"ru.delta"


def difference(a,b):
    if not b:
        raise ValueError("Missing base")
    b = (b*((len(a)+len(b)-1)//len(b)))[:len(a)]
    return (int.from_bytes(a,"little") ^ int.from_bytes(b,"little")).to_bytes(len(a),"little")


def originals():
    for key,entry in sorted(dict(p.files()).items()):
        if key.startswith(("data/character/","data/system/")) and key.endswith(".dat") and not key.endswith("cardlist.dat"):
            yield key,entry


def base(data,frame):
    a,b,w,h,stride,depth = frame
    if depth not in (24,32) or w!=stride:
        raise ValueError(frame)
    buf=b"".join(c*n for n,c in struct.iter_unpack("<I4s",data[a+17:b]))
    if len(buf)!=4*w*h:
        raise ValueError(frame)
    return buf


def pack():
    from PIL import Image
    out=bytearray(b"IAMP1")
    found=set()
    for key,entry in originals():
        folder=p.LANG/key[5:-4]
        files=sorted(folder.glob("*.png"))
        if not files:
            continue
        data=p.read(entry)
        frames=list(p.frames(data))
        for file in files:
            with Image.open(file) as im:
                w,h=im.size
                raw=im.convert("RGBA").tobytes("raw","BGRA")
            delta=zlib.compress(difference(raw,base(data,frames[int(file.stem)])),9)
            name=file.relative_to(p.LANG).as_posix().encode()
            out.extend(struct.pack("<HHHI32s",len(name),w,h,len(delta),hashlib.sha256(raw).digest()))
            out.extend(name+delta)
            found.add(file)
    if found!=set(p.LANG.rglob("*.png")) or not found:
        raise ValueError("Unmapped texture")
    tmp=DEST.with_suffix(".tmp")
    tmp.write_bytes(out)
    tmp.replace(DEST)
    print(len(found),"texture deltas,",len(out),"bytes")


def restore():
    from PIL import Image
    fs=dict(originals())
    previous=None
    count=0
    with DEST.open("rb") as f:
        if f.read(5)!=b"IAMP1":
            raise ValueError("Unknown format")
        while header:=f.read(42):
            n,w,h,length,digest=struct.unpack("<HHHI32s",header)
            path=(p.LANG/f.read(n).decode()).resolve()
            rel=path.relative_to(p.LANG.resolve())
            key="data/"+rel.parent.as_posix()+".dat"
            if path.suffix!=".png" or not path.stem.isdecimal() or key not in fs:
                raise ValueError(rel)
            if previous!=key:
                data=p.read(fs[key])
                frames=list(p.frames(data))
                previous=key
            raw=difference(zlib.decompress(f.read(length)),base(data,frames[int(path.stem)]))
            if len(raw)!=4*w*h or hashlib.sha256(raw).digest()!=digest:
                raise ValueError(f"Incompatible game resources for {rel}")
            if path.exists():
                with Image.open(path) as old:
                    if old.size!=(w,h) or old.convert("RGBA").tobytes("raw","BGRA")!=raw:
                        raise FileExistsError(f"Local changes in {rel}. Back up this file first.")
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                Image.frombytes("RGBA",(w,h),raw,"raw","BGRA").save(path)
            count+=1
    print(count,"textures verified")


if __name__=="__main__":
    if sys.argv[1:]==["pack"]:
        pack()
    elif sys.argv[1:]==["restore"]:
        restore()
    else:
        sys.exit("Usage: assets.py restore | pack")
