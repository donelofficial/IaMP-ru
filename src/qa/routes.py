"""Configure the private test copy only, after setup.py."""
import json
import sys
from pathlib import Path
from setup import p

root = p.ROOT.parent/".tools/verify"
game = root/p.GAME.name
if (game/"th075bgm.dat").read_bytes() != b"\0\0" or not (root/"IaMP-ru/qa").is_dir():
    raise RuntimeError("Run setup.py first")
actor,branch = map(int,sys.argv[1:3])
assert 0<=actor<(11 if 'training' in sys.argv else 10) and 0<=branch<=2
hacks = {}
points = {}
def hook(key,addr,code):
    points[key]=dict(addr=hex(addr),expected=code,cavesize=len(bytes.fromhex(code)))
def patch(key,addr,code,new):
    hacks[key]=dict(addr=hex(addr),expected=code,code=new or '90'*len(bytes.fromhex(code)))
mode = next((i for i,name in enumerate(('route','record','playback','settings','hud'))
             if name in sys.argv[3:]),0)
if 'multi' in sys.argv:
    mode=5
if 'training' in sys.argv:
    mode=8
if 'banner' in sys.argv:
    if mode or 'batch' in sys.argv:
        raise ValueError('Banner inspection pauses one battle')
    mode=7
if mode and mode!=7 and ('assist' in sys.argv or 'batch' in sys.argv):
    raise ValueError('Replay and interface tests use normal game parameters')
if 'inspect' in sys.argv:
    if mode!=2: raise ValueError("Use playback inspect")
    mode=6
patch('load',0x60363f,'98346000',{2:'f7316000',6:'f7316000',3:'46336000'}.get(mode,'a1316000'))
patch('story',0x6714b4,'00','05' if mode==8 else '03')
patch('hero',0x6714c8,'00','%02x'%actor)
if mode not in (3,4,6):
    patch('wait',0x603539,'6aff8b559452ff1520716500',None)
if mode not in (3,4,7,8) and 'show' not in sys.argv:
    patch('draw',0x43b1c9,'ff5208',None)
    patch('present',0x43b3da,'e8f1010000',None)
    patch('paused',0x43b483,'e848010000',None)
hook('route_step',0x602fa0,'8b857cfeffff')
hook('route_keys',0x445701,'b938166700')
hook('route_keys#end',0x4250d1,'b938166700')
for addr in (0x42f46f,0x4388e3,0x42aba3,0x42bce3,0x42d35d,0x43ac15,0x429ded):
    hook('route_keys#%x'%addr,addr,'b938166700')
hook('route_fade',0x602f76,'668b45c4668945cc')
hook('route_line',0x4134ca,'8b45d88a4d18')
hook('route_after',0x602fb5,'0fb745c40fb74dcc')
hook('route_keys#credits',0x439fa1,'b938166700')
file=root/"IaMP-ru/qa/th075.v1.11.js"
file.write_text(json.dumps(dict(binhacks=hacks,breakpoints=points)))
(game/"route.ini").write_text(f"{actor} {branch} {int('batch' in sys.argv)} {int('assist' in sys.argv)} {mode}")
cfg=bytearray((p.ROOT/"config/ru075.ini").read_bytes())
if 'level' in sys.argv:
    level=int(sys.argv[sys.argv.index('level')+1])
    if level not in range(4) or mode in (1,2,5,6):
        raise ValueError('Choose a story difficulty from 0 to 3')
    cfg[86]=level
cfg[-2:]=b"\0\0"
(game/"ru075.ini").write_bytes(cfg)
