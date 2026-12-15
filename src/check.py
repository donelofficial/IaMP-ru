"""Read-only validation of the on-disk overlay for the bundled TH075 v1.11."""
from collections import Counter
import re
import struct
from labels import HUD, LEVEL_EDGES, banner_widths
from battle import BANNERS, STORY, LEVELS, align_patterns
from prepare import (GAME, LANG, ROOT, CHARS, PAIR, FRAME, MUSIC, CARDS, SCENE,
                     load, read, files, xor, frames, scene, cards, music, menu, texture,
                     COLOR, directories, compile_frame, frame_bytes, NAMES)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_config():
    exe = (GAME/"th075.exe").read_bytes()
    base = LANG.parent.parent/"base_tasofro"
    run = load(ROOT/"config/ru.js")
    patches = [(ROOT/p["archive"]).resolve() for p in run["patches"]]
    require(patches == [base, LANG.parent], "Unexpected patch stack")
    count = 0
    for patch in patches:
        for path in patch.glob("th075*.js"):
            cfg = load(path)
            for section in ("breakpoints","binhacks"):
                for key, spec in cfg.get(section, {}).items():
                    expected = bytes.fromhex(spec["expected"])
                    if section == "breakpoints":
                        require(len(expected)==spec["cavesize"],key)
                    else:
                        code = re.sub(r"\[th075_(?:glyph|font)\]", "00000000", spec["code"])
                        require(len(bytes.fromhex(code)) == len(expected),key)
                    locations = spec["addr"]
                    for addr in locations if isinstance(locations,list) else [locations]:
                        offset = int(addr,16) - 0x400000
                        require(exe[offset:offset+len(expected)]==expected, f"{key} at {addr}")
                        count += 1
    dll = (ROOT/"bin/thcrap_tasofro_075.dll").read_bytes()
    peoff, = struct.unpack_from("<I",dll,60)
    require(dll[peoff:peoff+6]==b"PE\0\0\x4c\x01", "Expected a Win32 DLL")
    for name in ("thcrap_plugin_init", "BP_th075_resource", "BP_th075_image",
                 "BP_th075_caption", "BP_th075_dialog", "th075_font", "th075_glyph",
                 "BP_th075_title_keys","BP_th075_empty_score","BP_th075_empty_record","BP_th075_window_key",
                 "BP_th075_poll_keys"):
        require(name.encode()+b"\0" in dll, name)
    config = (ROOT/"config/ru075.ini").read_bytes()
    require(len(config)==90 and struct.unpack_from("<10I",config)==
            (255,30,32,17,31,59,60,61,62,1), "Player 1 defaults")
    require(struct.unpack_from("<10I",config,40)==
            (255,203,205,200,208,67,68,87,88,14), "Player 2 defaults")
    hacks = load(LANG.parent/"th075.v1.11.js")["binhacks"]
    for row,name in enumerate(("menu","stock","guard","recovery","action","position")):
        push = bytes.fromhex(hacks["th075_training_"+name]["code"])
        require(push==struct.pack("<Bf",0x68,138+24*row),"Training position "+name)
    return count


def verify_text(fs, stats):
    numbers = []
    speakers_in_endings = 0
    pages = load(ROOT/"wiki.json")
    names = load(ROOT/"src/cards.json")
    for idx, ch in enumerate(CHARS):
        key = f"data/character/{ch}/{ch}.sce"
        original, overlay = read(fs[key]), (LANG/key).read_bytes()
        require(ch in pages[idx+10]["url"].lower(), f"VS sequence {ch}")
        if idx < len(CHARS)-1:
            require(ch in pages[idx]["url"].lower(), f"Story sequence {ch}")
            for block in load(LANG/f"character/{ch}/scenario.txt.jdiff").values():
                for line in block["lines"]:
                    name,quote,_ = line.partition("«")
                    if quote and name.strip().rstrip(":") in [*NAMES,"Пачи","Реми"]:
                        require(name.endswith(": "),f"Missing speaker colon in {ch} — {line}")
                        speakers_in_endings += 1
        require(scene(original,idx,pages,stats)==overlay, f"Out of date {key}")
        mask = 0
        speakers = iter(r[0] for t in pages[idx]["tables"][1:] for r in t if r[0])
        section = 0
        for old,new in zip(xor(original,SCENE).split(b"\r\n"),
                           xor(overlay,SCENE).split(b"\r\n"),strict=True):
            if not old.startswith((b"P",b"N",b"E")):
                require(old==new, f"Command in {key}")
                if old.startswith(b"R"):
                    mask = int(old[1:])
                if old.startswith(b"B"):
                    section = int(old[1:])
                continue
            prefix,body,tail = new.split(b'"')
            head,src,suffix = old.split(b'"')
            require((prefix,tail)==(head,suffix), f"Speaker in {key}")
            if src.startswith(b"\\c"):
                require(COLOR.findall(body)==COLOR.findall(src), f"Colors in {key}")
                for j,match in enumerate(COLOR.finditer(src)):
                    row = (match.start()-8*j)//68
                    require(body.split(rb"\n")[row].startswith(match[0]),f"Speaker color in {key}")
                body = COLOR.sub(b"",body)
                if mask:
                    require(body.count(rb"\n")+1==mask.bit_length(), f"Pause in {key}")
                mask = 0
                num = re.search(rb"Ending No\.(\d+)",src)
                if num:
                    require(b"\x60 "+num[1]+b" " in body, f"Ending number in {key}")
                    numbers.append(int(num[1]))
                width, height = 68, 4
            else:
                width, height = 54, 3
                if section<200:
                    name = next(speakers)
                    require((prefix[:1]==b"P")==(name==NAMES[idx]), f"Protagonist in {key}")
                    if prefix.startswith(b"N"):
                        require(name in ("???","Рассказчик"),f"Unexpected narrator {name}")
            lines = body.split(rb"\n")
            require(not re.search(rb"[A-Za-z]{2,}",b" ".join(lines)), f"Latin in {key}")
            require(len(lines)<=height and max(map(len,lines))<=width, f"Layout in {key}")
            require(all(32 <= c < 129 or 160 <= c <= 223 or c == 255 for c in body),
                    f"Encoding in {key}")
        key = f"data/character/{ch}/cardlist.dat"
        if key in fs:
            data = (LANG/key).read_bytes()
            require(cards(read(fs[key]),names,stats)==data, key)
            require(len(xor(data,CARDS).splitlines())==100,key)
    require(sorted(numbers)==list(range(1,27)),numbers)
    require(speakers_in_endings==175,speakers_in_endings)
    raw = read(fs["musicroom.dat"])
    translated = (LANG/"musicroom.dat").read_bytes()
    require(music(raw,pages[-1],stats)==translated,"Music room")
    for src,dst in zip(xor(raw,MUSIC).splitlines(),xor(translated,MUSIC).splitlines(),strict=True):
        fields = dst.split(b",")
        require(len(fields)==4 and fields[::2]==src.split(b",",3)[::2], "Music room fields")


def check_layout(key,index,frame,w,h):
    """Measure the compiled alpha channel, including outlines and old glyph fragments."""
    is_name = key in HUD and HUD[key][0]==index
    is_spell = index in BANNERS.get(key,{})
    training = key=="data/system/battle.dat" and index==10
    if not is_name and not is_spell and not training and not (key=="data/system/option.dat" and index in (1,2)):
        return
    alpha = b"".join(bytes([pixel>>24])*n for n,pixel in PAIR.iter_unpack(frame[FRAME.size:]))
    def columns(top,bottom):
        return {x for x in range(w) if any(alpha[top*w+x:bottom*w:w])}
    if is_spell:
        ink = columns(0,h)
        require(ink and min(ink)>=6 and max(ink)<253, f"Spell clipping {key}/{index}")
        require(not any(alpha[:6*w]+alpha[25*w:]), f"Spell height {key}/{index}")
        title,level = BANNERS[key][index]
        require(re.fullmatch(r"[А-Яа-яЁё«», ·-]+",re.sub(r"\bI{1,3}\b","",title)),title)
        require(level is None or level in range(len(LEVELS)),title)
    elif training:
        for row in range(9):
            ink = columns(row*24,row*24+24)
            require(ink and max(ink)<240, f"Training row {row}")
            if row<7:
                require(max(ink)>180 and not ink.intersection(range(175,179)),f"Training hint {row}")
    elif is_name:
        ink = columns(0,h)
        require(ink and min(ink)>=2 and max(ink)<90, f"HUD clipping {key}")
    elif index==1:
        for i,edge in enumerate((270,432,432,432,304,304,432)):
            ink = columns(i*32,i*32+32)
            require(ink and min(ink)>=6 and 144+max(ink)+8<edge, f"Control collision {i}")
    else:
        ink = columns(0,32)
        for left,right in zip(LEVEL_EDGES,LEVEL_EDGES[1:]):
            label = ink.intersection(range(left,right))
            require(label and min(label)>left and max(label)<right-1,f"Level boundary {left}")
        hacks = load(LANG.parent/"th075.v1.11.js")["binhacks"]
        for name,edge in zip(("easy","normal","hard"),LEVEL_EDGES[1:-1],strict=True):
            push = bytes.fromhex(hacks["th075_level_"+name]["code"])
            require(int.from_bytes(push[1:],"little")==edge,"Level highlight "+name)


def verify_images(fs, stats):
    for folder in directories():
        key = "data/" + folder.relative_to(LANG).as_posix() + ".dat"
        mapping = {int(p.stem):p for p in folder.glob("*.png")}
        old, new = read(fs[key]), (LANG/key).read_bytes()
        prefix = 1+512*old[0]
        require(old[:prefix]==new[:prefix],f"Palette {key}")
        for i,(before,after) in enumerate(zip(frames(old),frames(new),strict=True)):
            a,b,_,_,_,depth = before
            x,y,w,h,stride,d = after
            if key in HUD and before[2]>=256 and before[3]==32 and depth==32:
                require(i in BANNERS[key],f"Untranslated spell {key}/{i}")
                require(new[x:y]!=old[a:b],f"Original banner {key}/{i}")
                stats["banners"] += 1
            if key=="data/system/title.dat" and i==1:
                source = menu()
                stats["menu"] += 1
            elif i in mapping:
                source = texture(mapping.pop(i),depth)
                stats["images"] += 1
            else:
                source = memoryview(old)[a:b]
            translated = compile_frame(key,i,source,frame_bytes)
            require(memoryview(new)[x:y]==translated,f"Texture {key} {i}")
            if translated is not source:
                if key=="data/system/title.dat" and i==2:
                    alpha = b"".join(bytes([pixel>>24])*n for n,pixel in PAIR.iter_unpack(translated[FRAME.size:]))
                    require(not any(alpha[w*150:]),"Unexpected control hint below the logo")
                if key=="data/system/battle.dat" and i==3:
                    require(new[x:y]!=old[a:b],"Untranslated duel border")
                check_layout(key,i,translated,w,h)
                stats["labels"] += 1
            elif isinstance(source,memoryview):
                continue
            runs = PAIR.iter_unpack(memoryview(new)[x+FRAME.size:y])
            require(d==depth and sum(n for n,_ in runs)==stride*h, f"RLE {key} {i}")
        require(not mapping,f"Missing frames in {key}")
        stats["image_archives"] += 1


def verify_patterns(fs,stats):
    seen = set()
    shared = {STORY[i][-1] for i in (0,6,7,8,9)}
    for actor,ch in enumerate(CHARS):
        key = f"data/character/{ch}/{ch}.pat"
        data = read(fs[key])
        overlay = (LANG/key).read_bytes()
        widths = banner_widths(f"data/character/{actor:02}.dat")
        require(overlay==align_patterns(data,actor,widths),key)
        # Independently whitelist changed bytes and check both viewport margins.
        original = bytearray(overlay)
        for m in re.finditer(rb"\x10\x00\x01\x00[\x01\x02]\x00",data):
            pos = m.start()-4
            if pos<0 or overlay[pos+2:pos+4]==data[pos+2:pos+4]:
                continue
            frame,x = struct.unpack_from("<Hh",overlay,pos)
            require(frame in widths and 6000<=pos<18000,(key,pos))
            left = 6-x
            require(10<=left and left+widths[frame]<=630,(key,frame))
            original[pos+2:pos+4] = data[pos+2:pos+4]
        require(original==data, f"Non-caption change in {key}")
        stats["patterns"] += 1
        if actor<len(STORY):
            cards_key = f"data/character/{ch}/cardlist.dat"
            rows = xor(read(fs[cards_key]),CARDS).decode("cp932").splitlines()
            for start in range(0,len(rows),4):
                group = rows[start:start+4]
                suffixes = ("",)*4 if group[1] in shared else ("-Easy-","","-Hard-","-Lunatic-")
                require(group==[group[1]+suffix for suffix in suffixes],
                        (ch,start))
                seen.add(group[1])
    require(seen=={title for _,*titles in STORY for title in titles},"Missing story spell")
    require(BANNERS["data/character/01.dat"][634]==("I · Грёзы звёздной пыли",0),"Marisa Easy")
    require([BANNERS["data/character/09.dat"][n][1] for n in (649,648,650,651)]==[0,1,2,3],
            "Suika level order")


if __name__ == "__main__":
    index = dict(files())
    print("Verified", verify_config(), "addresses")
    counters = Counter()
    verify_text(index,counters)
    verify_images(index,counters)
    verify_patterns(index,counters)
    expected = dict(story=1535, victory=152, endings=200, diagnostic=31, cards=1000,
                    comments=34, images=401, image_archives=105, labels=519, menu=1,
                    patterns=11, banners=337)
    require(counters==expected,dict(counters))
    print("OK",dict(counters))
