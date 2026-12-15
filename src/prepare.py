"""Build the IaMP thcrap overlay from the installed game and local translations."""
from pathlib import Path
import collections
from functools import lru_cache
import hashlib
import json
import re
import struct
import textwrap
import sys
from labels import compile_frame, NAMES, banner_widths
from battle import align_patterns

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT.parent / "TH07.5 ~ Immaterial and Missing Power"
LANG = ROOT / "repos/local/lang_ru/th075"
CHARS = "reimu marisa sakuya alice patchouli youmu remilia yuyuko yukari suika meiling".split()
SHA = "bd441e99075436e8dcad26f86ffcf5e6aac4f58b0ed3ee7442e4cb39d8e22c98"
SCENE, CARDS, MUSIC = (99,98,66), (96,97,65), (92,90,61)
FRAME = struct.Struct("<IIIBI")
PAIR = struct.Struct("<II")


def xor(data, keys):
    k, step, delta = keys
    out = bytearray(data)
    for i, x in enumerate(data):
        out[i] = x ^ k
        k = (k + step) & 255
        step = (step + delta) & 255
    return bytes(out)


def files():
    if hashlib.sha256((GAME / "th075.exe").read_bytes()).hexdigest() != SHA:
        raise ValueError("This overlay is for the original th075.exe v1.11 only")
    for name in ("th075.dat", "th075b.dat"):
        path = GAME / name
        size = path.stat().st_size
        with path.open("rb") as f:
            n, = struct.unpack("<H", f.read(2))
            header = xor(f.read(n*108), (100,100,77))
            if len(header) != n*108:
                raise ValueError(path)
            for raw, length, offset in struct.iter_unpack("<100sII", header):
                key = raw.partition(b"\0")[0].decode("cp932").lower().replace("\\","/")
                if offset < 2+n*108 or offset+length > size or ".." in key or ":" in key or key.startswith("/"):
                    raise ValueError(key)
                yield key, (path, offset, length)


def read(entry):
    path, offset, size = entry
    with path.open("rb") as f:
        f.seek(offset)
        b = f.read(size)
        if len(b) != size:
            raise EOFError(path)
        return b


def load(path):
    return json.loads(path.read_bytes())


def save(key, b):
    p = LANG / key
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix(p.suffix + ".tmp")
    temp.write_bytes(b)
    temp.replace(p)


# Slots which never start a two-byte SJIS character. The engine advances
# half an em per byte and consumes \cRRGGBB and \n before drawing.
RU = {chr(i+0x410): 0xa0+i for i in range(64)}
RU.update({"Ё":0x80, "ё":0xff})
PUNCT = str.maketrans({"—":"-", "―":"-", "–":"-", "№":"§", "«":"'", "»":"'",
    '"':"'", "♪":"~", "…":"...", "°":" град.", "○":"o", "\\":"/"})
RU["§"] = 0x60  # unused grave accent slot
COLOR = re.compile(rb"\\c[0-9a-fA-F]{6}")


def encode(text, width=None):
    text = " ".join(text.translate(PUNCT).split())
    if not text:
        raise ValueError("empty translation")
    if width:
        text = r"\n".join(textwrap.wrap(text, width, break_on_hyphens=False))
    return bytes(ord(c) if ord(c)<128 else RU[c] for c in text)


def ending_text(source, lines, mask):
    # Each bit of R marks a pause at the end of one of four 68-byte rows.
    # Color changes precede speakers at the start of an original row.
    colors = {}
    for i, match in enumerate(COLOR.finditer(source)):
        row, offset = divmod(match.start()-8*i, 68)
        if offset or row in colors:
            raise ValueError(source)
        colors[row] = match[0]
    fixes = {
        "Next Feast!": "До следующего пира!", "Congratulation!": "Поздравляем!",
        "TILT сработал.": "Сработала защита от наклона.",
        "Он не даёт вылить": "Она не даёт вылить", "множетво": "множество",
        "У неё не получилось из-за незрелости в суждениях?": "Ей помешала незрелость суждений?",
        "А можёт всё потому, что она была самую чуточку нечестной?":
            "А может, всё дело в том, что она чуть-чуть слукавила?",
        "...Никто и не заметил, что настоящая причина была в способностях Рейму.":
            "...Никто не заметил, что причина крылась в способностях Рейму.",
        "――": "—",
        "Нет, Ёму, элегантность вечности в повторении без конца. Это ваби.":
            "Нет, Ёму. Изящество вечности — в повторении. Это ваби.",
        "Как только запах разойдётся, весь загробный мир будет благоухать":
            "Когда запах разойдётся, весь загробный мир заблагоухает.",
    }
    words, breaks, required = [], set(), {}
    for i, line in enumerate(lines):
        for src, dst in fixes.items():
            line = line.replace(src, dst)
        if i in colors or "№" in line:
            required[mask.bit_length()-1 if "№" in line else i] = len(words)
        words.extend(encode(line).split())
        breaks.add(len(words))
    count = mask.bit_length() or len(textwrap.wrap(" ".join(lines),68))

    @lru_cache(None)
    def wrap(row, start):
        if row == count:
            return (0, []) if start == len(words) else None
        if required.get(row, start) != start:
            return None
        best = None
        for stop in range(start+1,len(words)+1):
            part = b" ".join(words[start:stop])
            if len(part)>68:
                break
            rest = wrap(row+1,stop)
            if rest is None:
                continue
            cost = rest[0] + (68-len(part))**2 + (0 if stop in breaks else 2000)
            if best is None or cost < best[0]:
                best = cost, [colors.get(row,b"")+part] + rest[1]
        return best

    result = wrap(0,0)
    if not result or count > 4:
        raise ValueError((mask,lines))
    return rb"\n".join(result[1])


def scene(raw, idx, pages, stats):
    ch = CHARS[idx]
    story, end = [], {}
    if idx < 10:
        story = [r[1] for t in pages[idx]["tables"][1:] for r in t if r[0]]
        end = load(LANG / "character" / ch / "scenario.txt.jdiff")
    vs = {}
    page = pages[idx+10]
    for h, rows in zip(page["headings"][1:], page["tables"][1:], strict=True):
        who = h.removeprefix("против ")
        block = 300 if who == "Кто угодно" else 200+NAMES.index(who)
        vs[block] = [r[1] for r in rows if r[0]]
    lines = xor(raw, SCENE).split(b"\r\n")
    section = 0
    mask = 0
    spoken = endings = 0
    used = collections.Counter()
    for i, line in enumerate(lines):
        if line.startswith(b"B"):
            section = int(line[1:])
        if line.startswith(b"R"):
            mask = int(line[1:])
        if not line.startswith((b"P", b"E", b"N")):
            continue
        prefix, source, suffix = line.split(b'"')
        color = COLOR.match(source)
        if section >= 200:
            if section in vs:
                text = vs[section][used[section]]
                used[section] += 1
                stats["victory"] += 1
            else:
                if not any(w in source.decode("cp932") for w in ("バグ","困る")):
                    raise ValueError((ch, section))
                text = "Эта реплика не должна появляться."
                stats["diagnostic"] += 1
        elif color:
            endings += 1
            body = ending_text(source,end[str(endings)]["lines"],mask)
            mask = 0
            stats["endings"] += 1
        else:
            text = story[spoken]
            spoken += 1
            stats["story"] += 1
        if not color:
            text = text.replace("OK?", "Ясно?")
            body = encode(text,46)
            if body.count(rb"\n") >= 2:
                body = encode(text,54)
                if body.count(rb"\n") > 2:
                    raise ValueError(f"{ch}: text does not fit box {i}")
        if len(body) >= 500:
            raise ValueError((ch,i,len(body)))
        lines[i] = prefix + b'"' + body + b'"' + suffix
    if spoken != len(story) or endings != len(end) or any(len(v)!=used[b] for b,v in vs.items()):
        raise ValueError(f"{ch}: count mismatch in script")
    return xor(b"\r\n".join(lines), SCENE)


def cards(raw, names, stats):
    lines = xor(raw,CARDS).decode("cp932").split("\r\n")
    out = []
    for line in lines:
        if not line:
            out.append(b"")
            continue
        name, _, difficulty = line.partition("-")
        suffix = {"Easy-":" (легко)", "Hard-":" (сложно)", "Lunatic-":" (безумие)", "":""}
        out.append(encode(names[name.strip()] + suffix[difficulty]))
        stats["cards"] += 1
    return xor(b"\r\n".join(out), CARDS)


def music(raw, page, stats):
    comments = load(LANG/"musiccmt.js")
    out = []
    lines = xor(raw, MUSIC).splitlines()
    for i,(line,table) in enumerate(zip(lines,page["tables"],strict=True), 1):
        number, _, author, _ = line.split(b",",3)
        titles = {3:"Каприччио девушки", 12:"Хироари стреляет в странную птицу ~ Доколе?",
                  13:"Восточная чарующая мечта ~ Древний храм",
                  15:"Цветите славно, чёрные цветы вишни ~ Грань жизни",
                  16:"Тайна пира раскрыта", 17:"Опускается ночь ~ Вечерняя звезда",
                  18:"Онигасима волшебной страны ~ Исчезнувшая сила", 25:"Интермеццо"}
        title = encode(titles.get(i,table[0][0].removeprefix(f"No. {i} ")))
        parts = comments[str(i)]
        # IaMP splits on every comma, even inside a quoted field.
        title = title.replace(b",", b"\x7f")
        comment = encode(" ".join(s for s in parts if s!="@"), 71).replace(b",", b"\x7f")
        out.append(number+b',"'+title+b'",'+author+b',"'+comment+b'"')
        stats["comments"] += 1
    return xor(b"\r\n".join(out)+b"\r\n", MUSIC)


def frames(data):
    pos = 1 + data[0]*512
    while pos < len(data):
        w,h,stride,depth,length = FRAME.unpack_from(data,pos)
        stop = pos + FRAME.size + length
        if not 0 < w <= stride <= 4096 or not 0 < h <= 4096 or depth not in (8,16,24,32) or stop > len(data):
            raise ValueError((pos,w,h,stride,depth,length))
        yield pos,stop,w,h,stride,depth
        pos = stop
    if pos != len(data):
        raise ValueError("invalid texture list")


def frame_bytes(pixels,w,h,depth):
    from itertools import groupby
    runs = bytearray()
    for pixel, group in groupby(memoryview(pixels).cast("I")):
        runs.extend(PAIR.pack(sum(1 for _ in group), pixel))
    return FRAME.pack(w,h,w,depth,len(runs)) + runs


def menu():
    """Rasterize the menu font in the 10 fixed 231x25 sprite slots."""
    from PIL import ImageFont
    labels = ["Сюжет", "Аркада", "Дуэль", "Против ИИ", "Тренировка",
              "Повторы", "Музыка", "Итоги", "Настройки", "Выход"]
    font = ImageFont.truetype("calibrib.ttf", 22)
    pixels = bytearray(256*256*4)
    for y in range(153):
        for x,a in enumerate((90,175,245,245,175,90)):
            struct.pack_into("4B",pixels,(y*256+x)*4,206,173,141,a)
    for i,label in enumerate(labels):
        for stroke in (2,0):
            mask, (dx,dy) = font.getmask2(label,mode="L",stroke_width=stroke,anchor="ls")
            w,h = mask.size
            for idx,a in enumerate(bytes(mask)):
                if not a:
                    continue
                x = 28+dx+idx%w
                y = dy+idx//w+19
                if not (0 <= y < 25 and x < 256):
                    raise ValueError(label)
                pos = (256*(25*i+y)+x)*4
                if stroke:
                    struct.pack_into("4B", pixels, pos, 8,5,4,a)
                else:
                    struct.pack_into("4B", pixels, pos, (250-6*y)*a//255,
                                     (255-2*y)*a//255, 253*a//255,255)
    return frame_bytes(pixels,256,256,32)


def texture(png, depth):
    from PIL import Image
    if depth not in (24,32):
        raise ValueError(png)
    with Image.open(png) as im:
        w,h = im.size
        pixels = im.convert("RGBA").tobytes("raw","BGRA")
    if w % 4 or w>4096 or h>4096:
        raise ValueError(png)
    return frame_bytes(pixels,w,h,depth)


def hints():
    strings = {
        0x657c0c:"Закрыто",
        0x657d98:"Выберите сложность. В лёгком сюжете включена автозащита.",
        0x657de4:"Статичный фон снижает нагрузку.",
        0x657e18:"Отображать 30 кадров в секунду вместо 60. Снижает нагрузку.",
        0x657e70:"Показывать время до восстановления противника в воздухе.",
        0x657ebc:"Громкость музыки.",
        0x657edc:"Громкость звуковых эффектов.",
        0x657efc:"Вернуться в главное меню."
    }
    data = (GAME/"th075.exe").read_bytes()
    if data.find("難易度を選択".encode("cp932")) != 0x257d98:
        raise ValueError("unexpected PE layout")
    hacks = {}
    title = 0x65a148
    strings[title] = "Тохо Суймусо 7.5 v1.11"
    for addr,text in strings.items():
        old = data[addr-0x400000:].partition(b"\0")[0] + b"\0"
        new = (text.encode("utf8") if addr == title else encode(text,46)) + b"\0"
        if len(new)>len(old):
            raise ValueError(text)
        hacks["option_"+hex(addr)] = {"addr":hex(addr), "expected":old.hex(),
                                       "code":new.ljust(len(old),b"\0").hex()}
    (LANG.parent/"th075.js").write_text(json.dumps({"binhacks":hacks},indent=2),
                                        encoding="utf-8",newline="\n")


def directories():
    return sorted({p.parent for p in LANG.rglob("*.png")} | {LANG/"system/result"})


def graphics(fs, stats):
    for folder in directories():
        key = "data/" + folder.relative_to(LANG).as_posix() + ".dat"
        if "--menu-only" in sys.argv and key != "data/system/title.dat":
            continue
        data = read(fs[key])
        patch = {int(p.stem):p for p in folder.glob("*.png")}
        output = bytearray(data[:1+data[0]*512])
        for i,(a,b,w,h,stride,depth) in enumerate(frames(data)):
            if i == 1 and key == "data/system/title.dat":
                frame = menu()
            elif i in patch:
                frame = texture(patch.pop(i),depth)
                stats["images"] += 1
            else:
                frame = memoryview(data)[a:b]
            translated = compile_frame(key,i,frame,frame_bytes)
            if translated is not frame:
                stats["labels"] += 1
            output.extend(translated)
        if patch:
            raise ValueError(patch)
        save(key, output)
        stats["image_archives"] += 1
    if "--menu-only" not in sys.argv:
        for i,ch in enumerate(CHARS):
            key = f"data/character/{ch}/{ch}.pat"
            widths = banner_widths(f"data/character/{i:02}.dat")
            save(key,align_patterns(read(fs[key]),i,widths))
            stats["patterns"] += 1


def main():
    fs = dict(files())
    pages = load(ROOT/"wiki.json")
    names = load(ROOT/"src/cards.json")
    stats = collections.Counter()
    for i,ch in enumerate(CHARS):
        key = f"data/character/{ch}/{ch}.sce"
        save(key, scene(read(fs[key]),i,pages,stats))
        key = f"data/character/{ch}/cardlist.dat"
        if key in fs:
            save(key, cards(read(fs[key]),names,stats))
    save("musicroom.dat",music(read(fs["musicroom.dat"]),pages[-1],stats))
    hints()
    print(dict(stats), flush=True)
    if "--text-only" not in sys.argv:
        graphics(fs,stats)
        print(dict(stats))


if __name__ == "__main__":
    main()
