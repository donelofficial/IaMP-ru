"""Compile Russian strings into the fixed sprite rectangles used by IaMP."""
import re
import struct
from functools import lru_cache
from battle import BANNERS, LEVELS, MOVES

NARROW = "ARIALNB.TTF"
SERIF = "georgiaz.ttf"
BOLD = "calibrib.ttf"
WHITE = (255,255,255)
PALE = (207,210,255)
RED = (255,87,56)
SYSTEM = {"title":{2,3}, "option":{1,2}, "result":{1,2}, "resultlist":{1,2}, "replay":{1,2},
          "battle":{0,3,4,5,6,7,9,10}, "select":{4,7}, "staffroll":{7}}
NAMES = "Рейму Мариса Сакуя Алиса Пачули Ёму Ремилия Ююко Юкари Суйка Мэйлин".split()
HUD = {
    f"data/character/{i:02}.dat": (slot,name)
    for i,(slot,name) in enumerate(zip(
        (123,346,409,346,633,346,346,346,346,346,254),
        NAMES,
        strict=True))
}
LEVEL_EDGES = (0,58,114,186,256)
SUBTITLES = {
    "reimu": ("Магический реализм","Безжизненность","Охотница за привидениями",
              "Моё время","Будь что будет","Свет солнца и луны"),
    "marisa": ("Как кошка с собакой","Ночной храм","Тёмная комната","Алая магия",
               "Последний человек","Свет солнца и луны"),
    "sakuya": ("Битва у храма","Тёмная сторона","Лавка магии","Иной мир",
               "Час призраков","Свет солнца и луны"),
    "alice": ("Волшебный свет","Шестое чувство","Бесконечность","Ларец знаний",
              "Родственная душа","Невидимая магия"),
    "patchouli": ("Огненная мышь","Серебряный нож","Разум воды","Фабрика призраков",
                  "Другой мир","История Луны"),
    "youmu": ("Небытие","Волшебный меч","Маленький джинн","Время летит",
              "Вечный расчёт","Поверхностная активность"),
    "remilia": ("Быстрее света","Великий демон","Поторопись","Тайный мир",
                "Утренняя звезда","Пограничье"),
    "yuyuko": ("Лёгкая смерть","Магическая битва","Синтоистский храм","Место смерти",
               "Ночь видений","Ящик Пандоры"),
    "yukari": ("Доброе утро","Винное печенье","Молочный сахар","Лес под дождём",
               "Море нектара","Древний призрак"),
    "suika": ("Образцовая горничная","Волшебные куклы","Наполовину человек",
              "Разум демона","Гуманизм","Так близко и так далеко"),
}


@lru_cache(None)
def font(name,size):
    from PIL import ImageFont
    return ImageFont.truetype(name,size)


def banner_parts(title,level):
    def width(text,size):
        x,_,right,_ = font(BOLD,size).getbbox(text,stroke_width=1)
        return right-x
    size = 14
    end = 6+width(title,size)
    if end>252:
        size = 13
        end = 6+width(title,size)
    yield 6,end,title,size,WHITE
    if level is not None:
        text = LEVELS[level]
        yield end+6,end+6+width(text,13),text,13,(255,225,129)


def banner_widths(key):
    return {i:list(banner_parts(*row))[-1][1]-6 for i,row in BANNERS[key].items()}


def compile_frame(key,index,frame,pack):
    stage = re.fullmatch(r"data/character/(\w+)/stage([1-7])\.dat",key)
    system = key.removeprefix("data/system/").removesuffix(".dat")
    banner = BANNERS.get(key,{}).get(index)
    moves = key in MOVES and index==MOVES[key][0]
    if not banner and not moves and index not in ({0,2} if stage else SYSTEM.get(system,())) and HUD.get(key,(-1,))[0]!=index:
        return frame
    w,h,stride,depth,length = struct.unpack_from("<IIIBI",frame)
    if stride!=w or depth not in (24,32) or length!=len(frame)-17:
        raise ValueError((key,index))
    pixels = bytearray().join(c*n for n,c in struct.iter_unpack("<I4s",frame[17:]))
    if len(pixels)!=stride*h*4:
        raise ValueError(key)

    def label(box,text,size,face=BOLD,color=WHITE,align="center",stroke=0,background=None,
              baseline=None,fixed=False):
        left,top,right,bottom = box
        if not (0<=left<right<=w and 0<=top<bottom<=h):
            raise ValueError((key,index,box))
        for y in range(top,bottom):
            # Scrolling stage headings have a continuous shaded band.
            bg = pixels[y*w*4:y*w*4+4] if background=="band" else bytes(4)
            pixels[(y*w+left)*4:(y*w+right)*4] = bg*(right-left)
        for pts in range(size,size-1 if fixed else 8,-1):
            glyph = font(face,pts)
            x0,y0,x1,y1 = glyph.getbbox(text,stroke_width=stroke)
            if x1-x0<=right-left and y1-y0<=bottom-top:
                break
        else:
            raise ValueError((key,index,text))
        x = left if align=="left" else (left+right-x1+x0)//2
        y = (top+bottom-y1+y0)//2 if baseline is None else top+baseline+y0-glyph.getmetrics()[0]
        for border in ([stroke,0] if stroke else [0]):
            mask, (dx,dy) = glyph.getmask2(text,mode="L",stroke_width=border)
            r,g,b = (12,8,20) if border else color
            for i,a in enumerate(bytes(mask)):
                if not a:
                    continue
                u,v = x+dx-x0+i%mask.size[0], y+dy-y0+i//mask.size[0]
                if not (left<=u<right and top<=v<bottom):
                    raise ValueError((text,u,v))
                pos = (v*w+u)*4
                if depth==24 or (stroke and not border):
                    a0 = pixels[pos+3]
                    pixels[pos:pos+4] = bytes([(c*a+pixels[pos+k]*(255-a))//255
                                                for k,c in enumerate((b,g,r))]+[max(a,a0)])
                else:
                    pixels[pos:pos+4] = bytes((b,g,r,a))

    if banner:
        if w not in (256,512) or h!=32 or depth!=32:
            raise ValueError((key,index,w,h))
        pixels[:] = bytes(len(pixels))
        for left,right,text,size,color in banner_parts(*banner):
            if right>253:
                raise ValueError((key,index,text,right))
            label((left,4,right,26),text,size,BOLD,color,"left",1,baseline=16,fixed=True)
    elif moves:
        # A/B/C are action icons, independent of the keyboard layout.
        _,rows,triples = MOVES[key]
        for row in rows:
            y = round(row*15.5)
            for x in ((200,227) if row in triples else (227,)):
                label((x,y+2,x+13,y+14),"/",12,BOLD,(255,235,172))
        for row in {"data/character/012.dat":(6,10), "data/character/022.dat":(6,9),
                    "data/character/082.dat":(7,9)}.get(key,()):
            y = round(row*15.5)
            x = {"data/character/012.dat":203,"data/character/022.dat":201,
                 "data/character/082.dat":200}[key]
            label((x,y+2,x+11,y+14),"/",12,BOLD)
        if key=="data/character/102.dat":
            # Meiling's combo takes two lines. Keep the down arrow before B.
            for x,y in ((134,0),(187,0),(108,15),(173,15)):
                label((x,y+2,x+13,y+14),"/",12,BOLD,(255,235,172))
    elif key in HUD:
        # The right player has only 96 pixels before the viewport edge.
        # Keep the full name on the character selection screen.
        if (w,h)!=(128,16):
            raise ValueError((key,index,w,h))
        pixels[:] = bytes(len(pixels))
        label((0,0,90,16),HUD[key][1],13,BOLD,(255,244,208),stroke=1,baseline=12,fixed=True)
    elif stage:
        actor,num = stage[1],int(stage[2])
        if index==0:
            text = {6:"На границе",7:"Собирающиеся грёзы"}.get(num,f"Этап {num}")
            label((238,0,600,32),text,29,BOLD,(255,160,160),"left",1,"band")
        else:
            text = ("Чистота намерений" if actor=="suika" else "Земля демонов") if num==7 else SUBTITLES[actor][num-1]
            label((320,92,614,122),text,23,NARROW,stroke=1)
    elif system=="title":
        if index==2:
            # The input PNG also has lettering below the logo.
            pixels[150*w*4:] = bytes((h-150)*w*4)
        else:
            label((0,0,72,32),"©",17,"georgiab.ttf",(181,218,206))
    elif system=="staffroll":
        label((160,49,478,73),"Нематериальная и пропавшая сила",16,"georgiai.ttf",
              (24,23,36),background="band")
    elif system=="option" and index==1:
        # Screen x=144. Difficulty starts at 270, sliders at 304.
        for i,text in enumerate(("Сложность","Упростить фон","Пропуск кадров",
                                 "Таймер уязвимости","Музыка","Звуки","Вернуться в меню")):
            top = i*32
            pixels[top*w*4:(top+32)*w*4] = bytes(32*w*4)
            right = (118,220,220,220,146,146,220)[i]
            label((8,top,right,top+32),text,17,BOLD,WHITE,"left",1,baseline=22,fixed=True)
    elif system=="option":
        edges = LEVEL_EDGES
        pixels[:32*w*4] = bytes(32*w*4)
        for j,text in enumerate(LEVELS):
            label((edges[j]+1,0,edges[j+1]-1,32),text,17,BOLD,WHITE,
                  stroke=1,baseline=22,fixed=True)
        for x,text in ((65,"Мин."),(220,"Макс.")):
            label((x,54,x+36,72),text,13,BOLD,stroke=1,baseline=13,fixed=True)
    elif system=="result" and index==1:
        label((0,0,256,32),"Этап пройден",25,SERIF,(255,245,0))
        for j,text in enumerate(("Этап","Комбо","Время","Жизнь")):
            label((6,40+j*24,102,64+j*24),text,17,BOLD,PALE,"left",baseline=18,fixed=True)
        label((5,141,103,170),"Множитель",17,BOLD,RED,"left",baseline=21,fixed=True)
        for j,text in enumerate(("Итого","Очков")):
            label((5,191+j*24,102,215+j*24),text,17,BOLD,WHITE,"left",baseline=18,fixed=True)
    elif system=="result":
        for j,text in enumerate(LEVELS):
            label((0,32*j,95,32*j+32),text,17,BOLD,RED,"left",baseline=21,fixed=True)
    elif system=="resultlist" and index==1:
        for j,text in enumerate(LEVELS):
            y=24*(j+1)
            label((170,y,248,y+24),text,17,BOLD,(255,224,104),"left",1,baseline=17,fixed=True)
    elif system in ("resultlist","replay") and index==2:
        # H, E and T already exist. Slots 101-103 are unused in all names.
        for j,c in enumerate("ИГР",23):
            label((j*19,60,(j+1)*19,80),c,15,"timesbd.ttf",PALE)
    elif system=="select":
        # The two scrolling help strips describe player one's default bindings.
        starts = (137,221,339,467,721) if index==4 else (164,269,409,559,698)
        for x,c in zip(starts,("F1","F2","F3","F4","Esc"),strict=True):
            right=x+(38 if c=="Esc" else 15)
            label((x-6,0,right,16),c,15,BOLD,(255,225,129),background="band",fixed=True)
        x = 154 if index==4 else 179
        label((x,0,x+60,16),"Принять",14,NARROW,WHITE,"left",background="band")
    elif system=="replay":
        for x,r,text in ((2,67,"№"),(80,182,"Имя"),(229,318,"Дата"),
                         (319,399,"Игрок"),(420,494,"Режим")):
            label((x,1,r,19),text,17,BOLD,(221,221,221),baseline=14,fixed=True)
        for j,text in enumerate(NAMES):
            label((2,20+j*20,84,40+j*20),text,17,BOLD,PALE,"left",1,baseline=15,fixed=True)
        for j,text in enumerate(("Дуэль",*LEVELS,"Аркада-Л","Аркада-Н","Аркада-Т","Аркада-Б")):
            label((100,20+j*20,192,40+j*20),text,17,BOLD,PALE,"left",1,baseline=15,fixed=True)
        for j in range(10):
            label((102,221+j*17,193,238+j*17),f"Этап {j+1}" if j<9 else "Финал",
                  16,"georgiab.ttf",(255-24*j,255-27*j,255),"left")
    elif index==0:
        label((687,54,742,87),"Удары",23,NARROW,PALE)
        label((701,90,759,108),"Урон",17,BOLD,PALE)
        label((701,108,759,126),"Сила",17,BOLD,(161,149,255))
        for j in range(3):
            label((528,128+35*j,576,158+35*j),f"× {j+1}",21,BOLD,stroke=1)
        label((830,126,874,140),"Взято",12,BOLD)
    elif index==3:
        # The same tile scrolls along all four edges. Keep both rule lines.
        label((0,16,w,47),"граница дуэли",27,"segoeui.ttf",fixed=True)
    elif index in (4,6):
        label((0,0,w,h),"ВЫБОР СПЕЛЛ-КАРТЫ",48,SERIF)
    elif index==5:
        label((0,0,w,h),"АТАКА",99,"timesbd.ttf")
    elif index==7:
        label((0,0,w,h),"СРЫВ ЗАКЛИНАНИЯ",67,SERIF,(194,210,255))
    elif index==9:
        label((0,0,w,48),"БОНУС ЗА КАРТУ",35,SERIF,(255,43,30),stroke=2)
    elif index==10:
        for j,text in enumerate(("Сменить карту", "Число карт", "Автоблок соперника",
                                 "Укэми соперника", "Поведение соперника", "Позиция соперника",
                                 "Завершить спелл-карту", "Продолжить", "К выбору персонажа")):
            y = j*24
            label((0,y,256,y+24),text,17,BOLD,WHITE,"left",1,baseline=17,fixed=True)
            if j<7:
                hint = ("F1","F2/F3","F4","F5","F6","F7","F8")[j]
                label((179,y,237,y+24),f"[{hint}]",15,BOLD,(119,220,255),baseline=17,fixed=True)
        for j,row in enumerate((("Нет","Стоя"),("Сидя","Всегда"),("Сразу","Нет"),
                                ("Стоит","Сидит"),("Прыгает","Обычный ИИ"),("На месте","К центру"))):
            y = 288+24*j
            for left,right,text in ((0,71,row[0]),(73,200,row[1])):
                label((left,y,right,y+24),text,15,BOLD,(209,245,163) if j%2==0 else (255,223,131),
                      "left",baseline=17,fixed=True)
    return pack(pixels,w,h,depth)
