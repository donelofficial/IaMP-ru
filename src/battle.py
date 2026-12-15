"""IaMP 1.11 spell banners. The score list and the in-fight sprites are independent."""
import json
from pathlib import Path
import re
import struct

# Each group starts at the Easy frame, except Suika's fifth card.
# Some bosses share one frame for the final card on all four difficulties.
STORY = (
    (609, "符の壱「夢想妙珠連」", "符の弐「陰陽散華」", "符の参「魔浄閃結」", "力符「陰陽玉将」",
     "夢戦「幻想之月」", "無題「空を飛ぶ不思議な巫女」"),
    (634, "符の壱「スターダストレヴァリエ」", "符の弐「アステロイドベルト」",
     "符の参「マスタースパーク」", "星符「ドラゴンメテオ」"),
    (609, "符の壱「連続殺人ドール」", "符の弐「チェックメイド」", "手品「クロースアップ殺人鬼」"),
    (658, "符の壱「アーティフルチャンター」", "符の弐「ドールクルセイダー」", "魔光「デヴィリーライトレイ」"),
    (655, "符の壱「セントエルモエクスプロージョン」", "符の弐「デリュージュフォーティデイ」",
     "金土符「ジンジャガスト」"),
    (723, "符の壱「二重の苦輪」", "符の弐「心眼迷想斬」", "符の参「業風神閃斬」", "奥義「西行春風斬」"),
    (348, "符の壱「バッドレディスクランブル」", "符の弐「マイハートブレイク」",
     "符の参「ヘルカタストロフィー」", "夜符「クイーン・オブ・ミッドナイト」", "「レッドマジック」"),
    (247, "符の壱「幽夢の胡蝶」", "符の弐「白玉楼の垂れ彼岸」", "符の参「果てしなく昔の死地」",
     "桜花「未練未酌宴」", "「紫（むらさき）の彼岸は遅れて輝く」"),
    (282, "符の壱「四重結界」", "符の弐「八雲卍傘」", "符の参「八雲藍」",
     "外力「無限の超高速飛行体」", "幻想「第一種永久機関」"),
    (618, "符の壱「投擲の天岩戸」", "符の弐「坤軸の大鬼」", "符の参「追儺返しブラックホール」",
     "鬼火「超高密度燐禍術」", "疎符「六里霧中」", "「百万鬼夜行」"),
)
# Frame order for the player's three first and three second spell cards.
PLAYER = (
    ((122,556,558,555,557,559), "Самоцветы фантазии", "Круг, запечатывающий зло",
     "Драгоценная сфера инь-ян", "Печать фантазии", "Круг изгнания демонов", "Адская сфера инь-ян"),
    ((345,559,561,558,560,562), "Мастер-спарк", "Звёздная пыль грёз", "Солнце Оррери",
     "Магипушка «Файнл-спарк»", "Пылающая звезда", "Планетная система Оррери"),
    ((399,390,392,389,391,393), "Кукла-убийца", "Личное пространство", "Резьба по красному сердцу",
     "Призрачный убийца в ночном тумане", "Мир Сакуи", "Скульптура души"),
    ((385,387,383,386,388,384), "Искусная жертва", "Маленький легион", "Кукла Шанхай",
     "Возвращение в небытие", "Кукольная война", "Кукла Хорай"),
    ((327,328,329,330,331,332), "Столб святого Эльма", "Ноев потоп", "Элементальный комбайн",
     "Королевское пламя", "Молчаливая Селена", "Философский камень"),
    ((607,609,611,608,610,612), "Взмах нынешнего мира", "Удар призрачной медитации", "Колесо боли живых и мёртвых",
     "Взмах бесконечного будущего", "Лодка спасения в гавани грёз", "Дхарма мудрости живых и мёртвых"),
    ((195,191,193,190,192,194), "Красный замок без ночи", "Разбитое сердце", "Колыбель повелителя демонов",
     "Алая дьяволица", "Копьё Гунгнир", "Колыбель Дракулы"),
    ((219,215,217,214,216,218), "Призрачный кошмар", "Дорога к Ёмоцу-Хирасака", "Вечная мечта",
     "Вечный сон в стране грёз", "Назад из Ёми в Гэнсокё", "Билет в вечный мир"),
    ((193,194,196,192,195,197), "Четверной барьер", "Ран Якумо", "Граница двух и трёх измерений",
     "Чарующий четверной барьер", "Чэнь", "Материальный барьер"),
    ((309,310,311,312,313,314), "Бросок горы Тогакуси", "Железные узы", "Пропавшая сила",
     "Бросок Амэ-но-Тадзикарао", "Железная земля", "Пропавшая фиолетовая сила"),
    ((555,556,557,558,559,560), "Радужный ветряной колокольчик", "Блестящий самоцвет",
     "Разрушитель гор", "Безумный танец цветов", "Славная утренняя звезда", "Цветной разрушитель гор"),
)
LEVELS = ("Лёгкий","Норма","Трудный","Безумие")
# Compact forms for the 256-pixel HUD. The results list keeps full names.
SHORT = {
    "II · Плакучая сакура Хакугёкуро":"II · Сакура Хакугёкуро",
    "III · Вспышка кармического ветра":"III · Вспышка ветра кармы",
    "III · Земля мёртвых из древности":"III · Древняя земля мёртвых",
    "III · Чёрная дыра изгнания они":"III · Чёрная дыра изгнания",
    "Бесконечный сверхбыстрый полёт":"Вечный сверхбыстрый полёт",
    "Магия · Луч дьявольского света":"Магия · Дьявольский луч",
    "Металл и земля · Имбирный шквал":"Имбирный шквал",
    "Огонь они · Сверхплотное пламя":"Сверхплотное пламя они",
    "Разрежение · Шесть ри в тумане":"Шесть ри в тумане",
    "Сакура · Пир неутолённых желаний":"Пир неутолённых желаний",
    "Фокус · Убийца крупным планом":"Убийца крупным планом",
}
MOVES = {
    f"data/character/{i:02}2.dat": (slot, rows, triples)
    for i,(slot,rows,triples) in enumerate((
        (9,(),()), (9,(),()), (9,(),()), (9,(0,1,2),(0,2)),
        (9,(0,2,3,4),(4,)), (9,(3,4),()), (10,(0,2,3),(3,)),
        (9,(0,1,2,3),(0,2)), (11,(0,1,2,3,4),(0,3,4)),
        (9,(0,1,2,3),()), (9,(2,3,4,5),())))
    if rows or i in (1,2)
}


def build():
    names = json.loads(Path(__file__).with_name("cards.json").read_bytes())
    if {s for group in STORY for s in group[1:]} != names.keys():
        raise ValueError("Spell names and story frames differ")
    result = {}
    for i,(slots,*titles) in enumerate(PLAYER):
        frames = {slot:(text,None) for slot,text in zip(slots,titles,strict=True)}
        result[f"data/character/{i:02}.dat"] = frames
        if i==10:
            continue
        base,*keys = STORY[i]
        for j,key in enumerate(keys):
            first = base+4*j if i!=9 or j<2 else 640+4*(j-2)
            text = names[key].replace(" - ", " · ")
            text = SHORT.get(text,text)
            if i not in (2,3,4) and j==len(keys)-1:
                frames[first] = (text,None)
            else:
                order = (1,0,2,3) if first==648 and i==9 else range(4)
                for n,level in enumerate(order):
                    frames[first+n] = (text,level)
        # Unused "??????" slots use Easy / Hard / Lunatic / Normal.
        for n in range(28 if i not in (1,3) else 27):
            if i==9 or (i==6 and 17<=n<24) or (i==7 and n>=17):
                continue
            frames.setdefault(base+n,("Неизвестная карта",(0,2,3,1)[n%4]))
    result["data/character/09.dat"].update({626+n:("Невидимый туман",n) for n in range(4)})
    for i,first,extra in (
        (3,561,("Солнце Оррери","Планетная система Оррери")),
        (4,634,(*PLAYER[4][1:4],PLAYER[2][3],PLAYER[2][6],PLAYER[2][1])),
        (6,345,("Мастер-спарк",)), (9,345,("Мастер-спарк",)),
        (8,402,("Четверной барьер","Четверная бабочка смерти",
                "Призыв сикигами","Двойной призыв сикигами")),
    ):
        for n,text in enumerate(extra,first):
            result[f"data/character/{i:02}.dat"][n] = (text,None)
    return result


BANNERS = build()


def align_patterns(raw, actor, widths):
    """Move only label origins, leaving all actions and timing untouched."""
    data = bytearray(raw)
    seen = set()
    count = 0
    for m in re.finditer(rb"\x10\x00\x01\x00[\x01\x02]\x00",raw):
        pos = m.start()-4
        if not 6000 <= pos < 18000:
            continue
        frame,x = struct.unpack_from("<Hh",raw,pos)
        if frame not in widths:
            continue
        if not (-550<=x<=-320 or -12<=x<=2):
            raise ValueError((actor,pos,x))
        right = x < -300
        seen.add((frame,right))
        count += 1
        # The first visible column is at local x=6 on either side.
        struct.pack_into("<h",data,pos+2,widths[frame]+6+10-640 if right else -4)
    if count!=(36,35,36,28,36,36,36,34,36,36,12)[actor]:
        raise ValueError(("Unexpected spell layout",actor,count))
    for slot in PLAYER[actor][0]:
        if not all((slot,side) in seen for side in (True,False)):
            raise ValueError(("Missing player spell",actor,slot))
    return bytes(data)
