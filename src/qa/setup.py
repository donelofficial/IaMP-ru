"""Create an isolated offline game copy for the native tests. Does not launch it."""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import prepare as p


def configure(root):
    config = p.load(p.ROOT/"config/ru.js")
    config["patches"].append({"archive":"qa/"})
    (root/"config/ru.js").write_text(json.dumps(config),encoding="ascii")
    patch = root/"qa"
    patch.mkdir(exist_ok=True)
    (patch/"patch.js").write_text('{"id":"test_scene","title":"Test only"}',encoding="ascii")
    spec = {"binhacks":{"qa_scene":{"addr":"0x60363f","expected":"98346000","code":"4e316000"}},
            "breakpoints":{"qa075":{"addr":"0x43a0d4","cavesize":10,"expected":"8b4de8c7411400000000"}}}
    for name,addr in [("title","43ac15"),("scores","430db9"),("options","429ded"),("select","4388e3")]:
        spec["breakpoints"]["qa_"+name]=dict(addr="0x"+addr,cavesize=5,expected="b938166700")
    (patch/"th075.v1.11.js").write_text(json.dumps(spec),encoding="ascii")


if __name__=="__main__":
    dest = p.ROOT.parent/".tools/verify"
    dest.mkdir(parents=True,exist_ok=False)
    game = dest/p.GAME.name
    game.mkdir()
    (game/"replay").mkdir()
    for name in ("th075.exe","th075.dat","th075b.dat","config.ini","score.dat"):
        if (p.GAME/name).is_file():
            shutil.copyfile(p.GAME/name,game/name)
    shutil.copyfile(p.ROOT/"config/ru075.ini",game/"ru075.ini")
    (game/"th075bgm.dat").write_bytes(b"\0\0")
    for folder in ("repos","bin","config"):
        shutil.copytree(p.ROOT/folder,dest/"IaMP-ru"/folder)
    shutil.copyfile(p.ROOT/"src/Touhou-7.5-RU.cmd",dest/"Touhou-7.5-RU.cmd")
    configure(dest/"IaMP-ru")
