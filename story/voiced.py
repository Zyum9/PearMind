import math, random, subprocess, sys, wave, os
import numpy as np
from PIL import Image, ImageDraw
exec(open('make.py').read().split('def wrap')[0].split('def person')[0])
from PIL import ImageFont
exec('def grad'+open('make.py').read().split('def grad')[1].split('# day, background')[0])
SKIN=(240,196,160); HOOD=(36,160,150); HOOD2=(24,116,110); WHITE=(255,255,255); YEL=(255,206,60); RED=(255,70,80)
def hero(mood,blink,talk):
    k=('h',mood,blink,talk)
    if k in cache: return cache[k]
    im,d=canvas(600,1000)
    def E(b,f,o=INK,w=7): d.ellipse(S(*b),fill=f,outline=o,width=w*2)
    def R(b,r,f): d.rounded_rectangle(S(*b),r*2,fill=f,outline=INK,width=14)
    def L(p,w=9,c=INK): d.line(S(*p),fill=c,width=w*2,joint='curve')
    R((195,780,290,990),36,(46,50,78)); R((310,780,405,990),36,(46,50,78))
    E((95,40,505,520),HOOD2)
    R((150,450,450,830),90,HOOD); L((300,520,300,800),5,HOOD2)
    for a,b in((165,90),(435,510)):
        L((a,520,b,740),62); L((a,520,b,740),48,HOOD); E((b-36,715,b+36,787),SKIN)
    E((150,110,450,490),SKIN)
    d.chord(S(148,90,452,330),180,360,fill=(52,34,30),outline=INK,width=14)
    d.polygon(S(160,210,250,150,230,235,330,160,320,225,440,205,420,140,200,130),fill=(52,34,30))
    for x in(232,368):
        if blink: L((x-36,300,x,312,x+36,300))
        else:
            r=50 if mood=='shock' else 40
            E((x-r,300-r,x+r,300+r),WHITE,w=6); p=13 if mood=='shock' else 19
            E((x-p,304-p,x+p,304+p),INK); E((x-2,288,x+12,302),WHITE,None,0)
    bl={'shock':(-34,-34),'strain':(14,-24),'sad':(-24,10),'calm':(0,0)}[mood]
    L((185,232+bl[0],268,232+bl[1]),13); L((332,232+bl[1],415,232+bl[0]),13)
    L((302,310,288,372,308,378),6)
    if talk or mood=='shock': E((270,400,330,462 if mood=='shock' else 440),(110,34,50))
    elif mood=='strain':
        R((245,405,355,445),14,WHITE); L((247,425,353,425),4)
    else: d.arc(S(250,420,350,480),200,340,fill=INK,width=16)
    if mood in('strain','shock'): E((430,190,458,240),(130,200,250),w=5)
    cache[k]=done(im); return cache[k]
def put(im,sp,cx,cy,s=1.0,a=0):
    if s!=1: sp=sp.resize((int(sp.width*s),int(sp.height*s)),Image.BILINEAR)
    if a: sp=sp.rotate(a,Image.BILINEAR,expand=True)
    im.paste(sp,(int(cx-sp.width/2),int(cy-sp.height/2)),sp)
def phone(lines,big,col):
    k=('p',big,col,tuple(lines))
    if k in cache: return cache[k]
    im=Image.new('RGBA',(620,1000),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((60,0,560,940),70,fill=(16,16,28),outline=INK,width=12)
    d.rounded_rectangle((85,30,535,910),48,fill=(28,32,58))
    d.text((310,190),big,font=font(120,900),fill=col,anchor='mm')
    for i,l in enumerate(lines):
        d.rounded_rectangle((115,320+i*130,505,425+i*130),28,fill=(48,54,92))
        d.text((310,372+i*130),l,font=font(38,800),fill=WHITE,anchor='mm')
    for x in(20,520):
        d.rounded_rectangle((x,620,x+80,1000),40,fill=HOOD,outline=INK,width=10)
        d.ellipse((x-5,570,x+85,690),fill=SKIN,outline=INK,width=10)
    cache[k]=im; return im
ROOM=grad((38,34,66),(20,16,34)); d=ImageDraw.Draw(ROOM)
d.rounded_rectangle((250,330,830,900),20,fill=(28,44,86),outline=INK,width=16)
random.seed(3)
for _ in range(60):
    x,y=random.randint(280,780),random.randint(600,860); d.rectangle((x,y,x+20,y+28),fill=(246,200,100))
d.line((540,330,540,900),fill=INK,width=14); d.rectangle((0,1400,1080,1920),fill=(34,26,44))
STREET=background('night'); RAIN=background('rain'); RUIN=background('ruin')
# (time, weight kg, battery, shot, captions, extra)
SC=[
 ('ДЕНЬ 1 · 07:00',1,82,'alarm',['Звонит *будильник.*','Ты берёшь телефон…','и он *тянет руку* вниз.'],None),
 ('ДЕНЬ 1 · 07:02',1,81,'face',['Ложка. Кружка. Ключи.','Всё стало тяжелее','на *килограмм.*'],None),
 ('ДЕНЬ 1 · 07:15',1,76,'news',['Ты открываешь новости.','Завтра будет *плюс два.*','Послезавтра *плюс три.*'],None),
 ('ДЕНЬ 5 · 18:40',5,44,'bag',['Надо уходить из квартиры.','Рюкзак уже *тянет к земле.*','Бросай всё *лишнее.*'],(1,'БРОСАЙ ЛИШНЕЕ')),
 ('ДЕНЬ 9 · 21:10',9,27,'rain',['Начинается *дождь.*','Каждая капля *девять кило.*','Не выходи! Жди *под мостом.*'],(2,'НЕ ПОД ДОЖДЬ')),
 ('ДЕНЬ 14 · 02:33',14,9,'ceil',['Ты просыпаешься от *треска.*','Потолок тяжелеет','*вместе со всем.*','Вставай. *Сейчас.*'],(3,'ПУСТО СВЕРХУ')),
 ('ДЕНЬ 14 · 02:35',14,4,'door',['За дверью *детский голос:*','«Открой, пожалуйста».','Дверь весит почти *полтонны.*','У тебя *одна попытка.*'],None),
 ('ДЕНЬ 14 · 02:36',14,2,'choice',['Открыть? Или *спасаться самому?*','Решай. *Пиши в комментариях.*'],None),
]
def chunks(c):
    out=[]; on=False
    words=[]
    for w in c.split():
        if w.startswith('*'): on=True
        words.append((w.strip('*'),on))
        if w.endswith('*'): on=False
    for i in range(0,len(words),2): out.append(words[i:i+2])
    return out
def say(text):
    if os.environ.get('FAKE_TTS'): return np.zeros(int(44100*(.3+.065*len(text))))
    subprocess.run([sys.executable,'-m','piper','-m','ru_RU-dmitri-medium','-f','v.wav'],input=text.encode(),check=True)
    raw=subprocess.run(['ffmpeg','-loglevel','error','-i','v.wav','-ar','44100','-ac','1','-f','s16le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,'<i2').astype(float)/32768
TL=[]; VOICE=[]
for s in SC:
    t=.3; ev=[]; vo=[]
    for c in s[4]:
        x=say(c.replace('*','')); vo.append((t,x)); d=len(x)/44100
        ch=chunks(c); total=sum(len(w)+1 for g in ch for w,_ in g); at=t
        for g in ch:
            ev.append((at,g)); at+=d*sum(len(w)+1 for w,_ in g)/total
        t+=d+.25
    VOICE.append(vo); TL.append((ev,int((t+.45)*30)/30))
def caption(d,ch,age):
    f=font(int(84*min(1,.82+age*1.6)),900)
    lines=[ch]
    if d.textlength(' '.join(w for w,_ in ch),font=f)>900: lines=[[w] for w in ch]
    for j,l in enumerate(lines):
        tw=d.textlength(' '.join(w for w,_ in l),font=f); x=540-tw/2
        for w,hi in l:
            d.text((x,1400+j*104),w.upper() if False else w,font=f,fill=YEL if hi else WHITE,anchor='lm',stroke_width=10,stroke_fill=(10,6,16))
            x+=d.textlength(w+' ',font=f)
def frame(i,t):
    clock,kg,bat,shot,caps,rule=SC[i]; ev,dur=TL[i]
    talk=int(t*8)%2==0 and ev[0][0]<t<dur-1; blink=t%3.1<.13
    bob=math.sin(t*2.6)*8
    bg={'bag':STREET,'rain':RAIN,'ceil':ROOM,'door':ROOM,'choice':ROOM}.get(shot,ROOM)
    im=bg.copy(); d=ImageDraw.Draw(im,'RGBA'); shake=0
    if shot=='alarm':
        ring=math.sin(t*45)*4 if t<1.6 else 0
        put(im,phone(['Подъём!','+1 кг ко всему'],'07:00',WHITE),540+ring,900+min(1,max(0,t-2.6)*1.4)**2*190,1,ring/2)
        shake=14 if 2.9<t<3.4 else 0
    elif shot=='face': put(im,hero('shock',blink,talk),540,1190+bob,1.6)
    elif shot=='news': put(im,phone(['ВСЁ ТЯЖЕЛЕЕТ','Завтра: +2 кг','Среда: +3 кг','Причина: ???'],'СРОЧНО',RED),540,870+bob,1)
    elif shot=='bag':
        put(im,hero('strain',blink,talk),540+math.sin(t*30)*3,990+bob)
        for n,(name,w) in enumerate((('Вода',11),('Ноутбук',7),('Фото мамы',5))):
            y=520+n*110; gone=t>2.6+n*1.1 and n<2
            d=ImageDraw.Draw(im,'RGBA')
            d.rounded_rectangle((640,y,1030,y+88),26,fill=(120,30,40,235) if gone else (16,12,30,230),outline=RED if gone else YEL,width=4)
            d.text((662,y+44),f'{name}  {w} кг',font=font(36,800),fill=WHITE,anchor='lm')
            if gone: d.line((655,y+44,1015,y+44),fill=WHITE,width=7)
    elif shot=='rain':
        put(im,hero('strain' if t>3 else 'shock',blink,talk),540,1010+bob)
        d=ImageDraw.Draw(im,'RGBA'); r=random.Random(1)
        for k in range(38):
            x=r.randint(0,1080); y=(r.randint(0,1700)+t*(1400+r.randint(0,500)))%1700
            if t>4 and 200<x<880 and y>430: continue
            d.ellipse((x-13,y-26,x+13,y+28),fill=(165,205,255,235),outline=(30,40,70),width=4)
        if t>4: d.rectangle((150,360,930,450),fill=(70,66,80),outline=INK,width=10)
        shake=8 if int(t*3)%3==0 else 0
    elif shot=='ceil':
        put(im,hero('shock',blink,talk),540,1100+bob,1.25)
        d=ImageDraw.Draw(im,'RGBA'); r=random.Random(7)
        for k in range(int(min(t,6)*2)):
            x,y=r.randint(100,980),0; p=[(x,y)]
            for _ in range(5): x+=r.randint(-60,60); y+=r.randint(20,75); p.append((x,y))
            d.line(p,fill=(200,190,210),width=7)
        for k in range(14):
            x=r.randint(0,1080); y=(r.randint(0,900)+t*700)%1000
            d.rectangle((x,y,x+16,y+16),fill=(190,180,200))
        d.rectangle((0,0,1080,1920),fill=(255,30,40,int(35+35*math.sin(t*7))))
        shake=int(3+t*2)
    elif shot=='door':
        d.rectangle((220,420,860,1420),fill=(104,66,52),outline=INK,width=18)
        d.ellipse((760,900,810,950),fill=YEL,outline=INK,width=6)
        d.rectangle((228,1400,852,1418),fill=(255,220,140))
        knock=(t%1.9)<.25
        if knock:
            d.text((540,640),'ТУК-ТУК',font=font(100,900),fill=WHITE,anchor='mm',stroke_width=10,stroke_fill=INK); shake=12
        if t>5: put(im,hero('strain',blink,False),250+math.sin(t*30)*3,1190,.85)
    else:
        put(im,hero('sad',blink,talk),540,930+bob,1.05)
        d=ImageDraw.Draw(im,'RGBA')
        for n,(txt,col) in enumerate((('1  ОТКРЫТЬ ДВЕРЬ',(40,170,110)),('2  БЕЖАТЬ ОДНОМУ',(200,60,70)))):
            y=1570+n*130; d.rounded_rectangle((140,y,940,y+105),34,fill=col,outline=WHITE if int(t*2)%2==n else INK,width=7)
            d.text((540,y+52),txt,font=font(48,900),fill=WHITE,anchor='mm')
    z=1+.07*t/dur
    if shot=='face': z=1+.22*min(1,t/.35)
    cw,ch_=int(1080/z),int(1920/z)
    dx=(1080-cw)//2+int(math.sin(t*71)*shake); dy=(1920-ch_)//2+int(math.cos(t*59)*shake)
    dx=max(0,min(dx,1080-cw)); dy=max(0,min(dy,1920-ch_))
    im=im.crop((dx,dy,dx+cw,dy+ch_)).resize((1080,1920),Image.BILINEAR)
    d=ImageDraw.Draw(im,'RGBA')
    d.rounded_rectangle((60,110,520,190),24,fill=(10,8,20,220))
    d.text((290,150),clock,font=font(36,800),fill=WHITE,anchor='mm')
    d.rounded_rectangle((800,110,1020,190),24,fill=(10,8,20,220))
    bc=RED if bat<15 else WHITE
    d.rounded_rectangle((825,132,895,168),8,outline=bc,width=4); d.rectangle((832,139,832+int(56*bat/100),161),fill=bc)
    d.text((955,150),f'{bat}%',font=font(34,800),fill=bc,anchor='mm')
    d.rounded_rectangle((330,215,750,305),30,fill=(255,206,60,255))
    d.text((540,260),f'ВСЁ: +{kg} КГ',font=font(48,900),fill=INK,anchor='mm')
    if rule and t>dur*.6:
        d.rounded_rectangle((110,1660,970,1760),28,fill=(10,8,20,235),outline=(80,230,240),width=5)
        d.text((540,1710),f'ПРАВИЛО {rule[0]}  |  {rule[1]}',font=font(42,900),fill=WHITE,anchor='mm')
    cur=[e for e in ev if e[0]<=t]
    if cur: caption(d,cur[-1][1],t-cur[-1][0])
    return im.convert('RGB')
def sound():
    sr=44100; frames=[int(d*30) for _,d in TL]; total=sum(frames)/30
    a=np.zeros(int(sr*total)+sr); t=np.arange(len(a))/sr; rng=np.random.default_rng(1)
    a+=.05*np.sin(2*np.pi*55*t)+.02*np.sin(2*np.pi*116.5*t)*(1+np.sin(2*np.pi*.11*t))
    def add(at,x):
        i=int(at*sr); x=x[:len(a)-i]; a[i:i+len(x)]+=x
    u=np.arange(int(sr*.6))/sr
    thud=.6*np.sin(2*np.pi*(80-45*u)*u)*np.exp(-6*u)
    tick=.07*np.sin(2*np.pi*900*u[:1500])*np.exp(-160*u[:1500])
    at=0
    for s,(ev,_),n in zip(SC,TL,frames):
        dur=n/30; shot=s[3]; add(at,thud)
        for e,_w in ev: add(at+e,tick*.5)
        if shot=='alarm':
            for k in range(6): add(at+k*.27,.2*np.sign(np.sin(2*np.pi*1150*u[:6000]))*.6)
            add(at+2.9,thud*1.3)
        if shot=='rain': add(at,.09*np.diff(rng.standard_normal(int(sr*dur)+1)))
        if shot in('ceil','choice','door'):
            for k in np.arange(.2,dur-.5,.85):
                add(at+k,thud*.45); add(at+k+.22,thud*.3)
        if shot=='door':
            for k in np.arange(0,dur-.5,1.9): add(at+k,thud*.9); add(at+k+.18,thud*.9)
        at+=dur
    a=a[:int(sr*total)]*.45
    at=0
    for vo,n in zip(VOICE,frames):
        for o,x in vo:
            i=int((at+o)*sr); x=x[:len(a)-i]; a[i:i+len(x)]+=x*.95
        at+=n/30
    with wave.open('b.wav','wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
if sys.argv[1]=='stills':
    sheet=Image.new('RGB',(360*len(SC),640))
    for i in range(len(SC)): sheet.paste(frame(i,TL[i][1]*.8).resize((360,640)),(360*i,0))
    sheet.save('stills2.png')
else:
    sound()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','b.wav','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-shortest','-movflags','+faststart','tmp2.mp4'],stdin=subprocess.PIPE)
    for i in range(len(SC)):
        for k in range(int(TL[i][1]*30)): p.stdin.write(frame(i,k/30).tobytes())
    p.stdin.close(); assert p.wait()==0
    os.replace('tmp2.mp4','../seriya1.mp4'); print(sum(d for _,d in TL))
