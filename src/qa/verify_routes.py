"""Verify the transitions and text fingerprints collected by routes.c."""
import hashlib
import itertools
from collections import defaultdict
from pathlib import Path
import re
import sys
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import prepare as p
from check import require

ROOT = Path(sys.argv[1]) if __name__=="__main__" and len(sys.argv)>1 else p.ROOT/"tests"
END = {1:8,2:9,0:10}


def fingerprint(data):
    result = 2166136261
    for value in data:
        result = ((result ^ value)*16777619)&0xffffffff
    return f"{result:08x}"


def reference(actor):
    name = p.CHARS[actor]
    file = (p.LANG/f"data/character/{name}/{name}.sce").read_bytes()
    groups = defaultdict(list)
    numbers = {}
    section = 0
    for row in p.xor(file,p.SCENE).split(b"\r\n"):
        if row.startswith(b"B") and int(row[1:])>=100:
            section = int(row[1:])
        if not row.startswith((b"E",b"N",b"P")) or section>=200:
            continue
        text = row.split(b'"')[1]
        groups[section].append(fingerprint(text))
        number = re.search(rb"\x60 (\d+)",text)
        if number:
            numbers[section-99] = int(number[1])
    return sum((groups[n] for n in range(100,107)),[]),groups,numbers


def run_cases(log):
    for case in re.split("^start ",log.read_text("ascii"),flags=re.M)[1:]:
        actor,branch = map(int,case.splitlines()[0].split())
        rows = [r.split() for r in case.splitlines()[1:]]
        scenes = [r for r in rows if r[0]=="scene"]
        if not scenes or scenes[-1][1]!="658308":
            raise ValueError(f"Unfinished run {actor}, {branch}")
        battles = [r for r in scenes if r[1]=="658334"]
        results = [r for r in scenes if r[1]=="658038"]
        finals = [r for r in scenes if r[1]=="657b7c"]
        slot = END[branch]
        expected = list(range(1,slot-2))
        ref = p.CHARS[actor],branch
        for items in (battles,results):
            require([int(r[2]) for r in items]==expected,(ref,items))
            require(all(int(r[3])==actor for r in items),ref)
        require(len(finals)==1 and int(finals[0][2])==slot and int(finals[0][3])==actor,ref)
        sequence = [r[1] for r in scenes if r[1] in ("658334","658038","657b7c")]
        require(sequence==["658334","658038"]*len(expected)+["657b7c"],ref)
        spent = [int(x[2]) for x,y in zip(battles,results) if int(y[5])<int(x[5])]
        require(spent=={0:[],1:[1],2:[6]}[branch],(ref,spent))
        story,groups,numbers = reference(actor)
        endings = {int(r[4]) for r in rows if r[0]=="ending"}
        require(endings=={numbers[slot]},(ref,endings))
        dialogue,ending = [],[]
        for row in rows:
            if row[0]=="scene":
                current = row[1]
            elif row[0]=="line" and row[1]!=fingerprint(b""):
                (ending if current=="657b7c" else dialogue).append(row[1])
        # Each pause re-renders the same block. Screen clears have an empty string.
        ending = [key for key,_ in itertools.groupby(ending)]
        require(ending==groups[slot+99],(ref,"ending text",len(ending)))
        require(dialogue==story[:len(dialogue)] and (branch or dialogue==story),(ref,"story",len(dialogue)))
        yield dict(actor=p.CHARS[actor],ending=numbers[slot],stages=len(battles),
                   opponents=[p.CHARS[int(r[4])] for r in battles],continued=spent,
                   dialogue=len(dialogue),ending_blocks=len(ending))


def replay(multi=False, prefix=""):
    def records(name):
        return [s.split() for s in (ROOT/f"{name}.log").read_text("ascii").splitlines()]
    before = records("multi" if multi else "record")
    after = records(prefix+("reloaded" if multi else "playback"))
    for rows,scene in ((before,"657fac"),(after,"658008")):
        scenes = [r[1] for r in rows if r[0]=="scene"]
        require(scenes[-3:]==["658334",scene,"658308"],scenes)
        if multi:
            require(scenes[-6:-3]==["658334","658038","657bb4"],scenes)
    require(any(r[:2]==["scene","658008"] for r in after[:6]),"Replay browser")
    require(any(r[0]=="battle" and r[2]=="1" and r[-1]=="2" for r in after),"Playback mode")
    # The live game also samples the pause menu and post-battle dialogue.
    # Playback ends before these. Compare each actual playback tick by stage.
    a,b = [{(int(r[1]),int(r[2])):list(map(int,r[3:])) for r in rows if r[0]=="sample"}
           for rows in (before,after)]
    stages = [1,2] if multi else [1]
    require(sorted({i for i,t in b})==stages,"Missing playback stage")
    final = {}
    for i in stages:
        ticks = [t for stage,t in b if stage==i]
        require(ticks==list(range(0,ticks[-1]+1,30)),("Missing samples",i))
        require(ticks[-1]>=(900 if multi and i==2 else 3000),"Short replay")
        require(max(t for stage,t in a if stage==i)-ticks[-1] in (0,30,60),"Truncated replay")
        final[i]=ticks[-1]
    require(all(a.get(key)==value for key,value in b.items()),"Replay drift")
    last=b[stages[-1],final[stages[-1]]]
    file = ROOT/("multi.rep" if multi else "single.rep")
    rep = file.read_bytes()
    require(len(rep)>60 and rep[14]==len(stages),"Invalid replay stage count")
    offsets = [int.from_bytes(rep[20+i*4:24+i*4],"little") for i in range(len(stages))]
    require(offsets[0]==0 and offsets==sorted(set(offsets)) and offsets[-1]<len(rep)-60,
            "Invalid replay offsets")
    return dict(last_sample_by_stage=final,samples=len(b),last_hp=last[:2],
                last_score=last[-1],size=len(rep),sha256=hashlib.sha256(rep).hexdigest())


if __name__=="__main__":
    runs = list(run_cases(ROOT/"all.log"))
    require(sorted(r["ending"] for r in runs)==list(range(1,27)),"Missing ending")
    require(sum(r["stages"] for r in runs)==158,"Battle count")
    require(sum(r["ending_blocks"] for r in runs)==200,"Ending count")
    require(sum(r["dialogue"] for r in runs if r["stages"]==7)==1535,"Story count")
    report = dict(assisted_story=True,unassisted_replays=[replay(),replay(True)],routes=runs)
    if ROOT==p.ROOT/"tests" or (ROOT/"battle-routes.log").is_file():
        require(list(run_cases(ROOT/"battle-routes.log"))==runs,"Battle overlay route drift")
        require([replay(m,"battle-") for m in (False,True)]==report["unassisted_replays"],
                "Battle overlay replay drift")
        print("Battle overlay matches all routes and both recordings")
    (p.ROOT/"routes.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8",newline="\n")
    print("OK",len(runs),"endings, 158 battles",report["unassisted_replays"])
