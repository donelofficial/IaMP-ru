"""Compare the game's parsed script and rendered bounds with the local overlay."""
import re
import sys
from pathlib import Path
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import prepare as p
from check import require

ACTIONS = dict(zip(b"PENFMWVR",(0,1,2,10,11,12,13,14)))
EMOTIONS = ["","普","決","嬉","余","怒","汗","惑","驚","負","一","二"]


def blocks(data):
    result = {}
    for line in p.xor(data,p.SCENE).split(b"\r\n"):
        if not line or line.startswith(b"#"):
            continue
        if line.startswith(b"B"):
            section = int(line[1:])
            require(section not in result,section)
            result[section] = []
            continue
        kind = ACTIONS[line[0]]
        if kind<=2:
            speaker,body,_ = line.split(b'"')
            arg = EMOTIONS.index(speaker[2:-1].decode("cp932"))-1
        else:
            body,arg = None,int(line[1:])
        result[section].append((kind,arg,body))
    return result


def verify(log):
    events = (log.parent/"menu-test.log").read_text("ascii").splitlines()
    required = ["0 title 0 45","1 title 9 200","2 title 8 44","3 options 0 45",
                "4 title 7 44","5 scores 0 45","6 title 0 44","7 select 0 45",
                "7 title 0 46","8 select 0 44","9 select 0 44","10 select 0 44"]
    require([e for e in events if e in required]==required,"Menu transition test")
    data = log.read_text("ascii")
    require("\0" not in data and data.endswith("done\n"),"Incomplete native test")
    rows = iter(data.splitlines())
    for scan in (203,205,200,208,44,45,46,47,1):
        sign = -1 if scan in (203,200) else 1
        require(next(rows)==f"input {scan} {sign} {2*sign} 0",f"Key {scan}")
    files = dict(p.files())
    counts = Counter()
    bounds = [[0,0],[0,0]]
    report = []
    for ch,name in zip(p.CHARS,p.NAMES,strict=True):
        require(next(rows)=="actor "+ch,ch)
        key = f"data/character/{ch}/{ch}.sce"
        src = blocks(p.read(files[key]))
        dst = blocks((p.LANG/key).read_bytes())
        require(src.keys()==dst.keys(),key)
        if ch!="meiling":
            require(all(i in dst for i in range(100,107)),f"Stage {ch}")
        require(all(i in dst for i in [*range(200,211),300]),f"VS {ch}")
        stats = Counter()
        numbers = []
        for section in sorted(dst):
            require(next(rows)==f"block {section} {len(dst[section])}",(ch,section))
            for i,(old,new) in enumerate(zip(src[section],dst[section],strict=True)):
                loc = ch,section,i
                parts = next(rows).split()
                kind,arg,body = new
                require(tuple(map(int,parts[:2]))==old[:2]==new[:2],loc)
                if body is None:
                    require(len(parts)==2,loc)
                    stats["commands"]+=1
                    continue
                require(len(parts)==5 and bytes.fromhex(parts[4])==body,loc)
                end = body.startswith(b"\\c")
                width,height = map(int,parts[2:4])
                require(0<width<=560 and 0<height<=(110 if end else 78),loc)
                bounds[end][0]=max(bounds[end][0],width)
                bounds[end][1]=max(bounds[end][1],height)
                if end:
                    stats["ending"]+=1
                    num = re.search(rb"Ending No\.(\d+)",old[2])
                    if num:
                        require(b"\x60 "+num[1]+b" " in body,loc)
                        numbers.append(int(num[1]))
                elif section>=200:
                    stats["debug" if body==p.encode("Эта реплика не должна появляться.") else "vs"]+=1
                else:
                    stats["story"]+=1
        counts.update(stats)
        nums = ", ".join(map(str,sorted(numbers))) or "—"
        report.append(f"| {name} | {stats['story']} | {nums} | {stats['ending']} | "
                      f"{stats['vs']} | {stats['debug']} |")
    require(list(rows)==["done"],"Unexpected records")
    require(counts==dict(story=1535,ending=200,vs=152,debug=31,commands=702),counts)
    print(counts,bounds)
    return render_reports(report,bounds)


def render_reports(report,bounds):
    english = [f"| {name} |"+row.split("|",2)[2]
               for name,row in zip(NAMES_EN,report,strict=True)]
    return {path:template.format(rows="\n".join(rows),dw=bounds[0][0],dh=bounds[0][1],
                                 ew=bounds[1][0],eh=bounds[1][1])
            for path,template,rows in (("QA.md",EN,english),("QA.ru.md",RU,report))}


NAMES_EN = "Reimu Marisa Sakuya Alice Patchouli Youmu Remilia Yuyuko Yukari Suika Meiling".split()
EN = """# Script tests · TH075 v1.11

[Русский](QA.ru.md)

[Routes, endings and replays](ROUTES.md) were tested separately.

The test module loaded all scripts through the game’s functions. For every block it checked commands, expressions, arguments and text. The game rendered the lines in memory. This test does not simulate combat or select endings based on battle results.

| Character | Story | Ending numbers | Ending blocks | Victory | Diagnostic |
| --- | ---: | --- | ---: | ---: | ---: |
{rows}
| Total | 1535 | 26 | 200 | 152 | 31 |

The script structure covered 70 stages, 121 fighter pairs and 11 groups of general victory lines. Meiling has no story campaign. The test verified 702 commands.

Maximum dialogue dimensions were {dw} × {dh} pixels. Endings reached {ew} × {eh} pixels. Both text areas are 560 pixels wide.

A copy of player one’s controller received synthetic DirectInput states for pressing, holding and releasing the arrow keys, Z, X, C, V and Esc.

The frame-by-frame test passed key codes to the plugin. Z opened options, results and character select. X returned to the previous menu. C reopened character select. This test did not use a physical keyboard.
"""
RU = """# Проверка сценариев TH075 v1.11

[English](QA.md)

[Проверка прохождений, концовок и повторов](ROUTES.ru.md) выполнена отдельно.

Тестовый модуль загрузил все сценарии через функции игры. Для каждого блока сверены команды, эмоции, аргументы и текст. Все реплики отрисованы в памяти движком игры. Тест не моделирует бои и выбор концовки по результатам прохождения.

| Персонаж | Сюжет | Номера концовок | Блоки концовок | Победы | Служебные |
| --- | ---: | --- | ---: | ---: | ---: |
{rows}
| Всего | 1535 | 26 | 200 | 152 | 31 |

Проверены 70 этапов по структуре сценариев, 121 пара бойцов и 11 групп общих победных реплик. У Мэйлин нет сюжетной кампании. Проверены 702 команды.

Максимальная ширина текста диалогов составила {dw} пикселя, высота {dh}. У концовок соответственно {ew} и {eh}. Ширина поля составляет 560 пикселей.

На копии контроллера первого игрока проверены нажатие, удержание и отпускание стрелок, Z, X, C, V и Esc. Использовались тестовые состояния DirectInput.

Покадровый тест передал коды нажатий обработчику плагина. Игра открыла настройки, итоги и выбор персонажа по Z, вернулась по X и снова открыла выбор персонажа по C. Физическая клавиатура в тесте не участвовала.
"""


if __name__=="__main__":
    log = p.ROOT.parent/".tools/verify"/p.GAME.name/"native-test.log"
    for path,result in verify(log).items():
        (p.ROOT/path).write_text(result,encoding="utf-8",newline="\n")
