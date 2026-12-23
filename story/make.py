import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30
F='font.ttf'
def font(s,w=800):
    f=ImageFont.truetype(F,s); f.set_variation_by_axes([w]); return f
INK=(28,22,38)
def canvas(w,h):
    im=Image.new('RGBA',(w*2,h*2),(0,0,0,0)); return im,ImageDraw.Draw(im)
def S(*a): return [v*2 for v in a]
def done(im): return im.resize((im.width//2,im.height//2),Image.LANCZOS)
cache={}
def person(kind,mood,blink,talk):
    k=(kind,mood,blink,talk)
    if k in cache: return cache[k]
    im,d=canvas(520,860)
    dad=kind=='dad'
    skin=(244,192,156); hair=(74,48,40) if dad else (170,82,44); shirt=(66,110,180) if dad else (232,104,92)
    E=lambda b,f,o=INK,wd=6: d.ellipse(S(*b),fill=f,outline=o,width=wd*2)
    R=lambda b,r,f: d.rounded_rectangle(S(*b),r*2,fill=f,outline=INK,width=12)
    L=lambda p,wd=8,c=INK: d.line(S(*p),fill=c,width=wd*2,joint='curve')
    if not dad: E((90,40,430,470),hair)
    R((165,650,245,850),34,(52,56,84)); R((275,650,355,850),34,(52,56,84))
    R((130,430,390,690),80,shirt)
    for x0,x1 in((140,70),(380,450)):
        L((x0,490,x1,650),54); L((x0,490,x1,650),42,shirt); E((x1-32,625,x1+32,689),skin)
    E((90,230,140,310),skin); E((380,230,430,310),skin)
    E((112,80,408,440),skin)
    if dad:
        d.pieslice(S(108,66,412,300),180,360,fill=hair,outline=INK,width=12)
        d.chord(S(125,270,395,442),10,170,fill=(150,110,96))
    else:
        d.pieslice(S(106,66,414,330),180,360,fill=hair,outline=INK,width=12)
        E((300,85,370,140),(250,206,72))
    for x in(195,325):
        if blink: L((x-30,255,x,265,x+30,255))
        else:
            r=40 if mood=='shock' else 32
            E((x-r,255-r,x+r,255+r),(255,255,255),wd=5)
            p=10 if mood=='shock' else 16
            E((x-p,258-p,x+p,258+p),INK); E((x-2,246,x+9,257),(255,255,255),None,0)
    brow={'calm':(0,0),'shock':(-30,-30),'sad':(-22,8),'strain':(10,-20),'happy':(-10,-10)}[mood]
    L((158,205+brow[0],230,205+brow[1]),11); L((290,205+brow[1],362,205+brow[0]),11)
    L((262,265,248,325,268,330),6)
    if talk or mood=='shock': E((230,352,290,352+(58 if mood=='shock' else 40)),(110,36,52))
    elif mood=='happy': d.chord(S(205,315,315,410),10,170,fill=(255,255,255),outline=INK,width=12)
    elif mood=='sad': d.arc(S(215,370,305,430),200,340,fill=INK,width=14)
    elif mood=='strain':
        R((210,360,310,398),12,(255,255,255)); L((212,379,308,379),4)
    else: d.arc(S(215,325,305,390),25,155,fill=INK,width=14)
    for x in(150,370): d.ellipse(S(x-24,305,x+24,335),fill=(240,140,130,120))
    if mood=='strain':
        for x,y in((405,140),(95,175)): E((x-13,y,x+13,y+36),(140,205,250),wd=4)
    cache[k]=done(im); return cache[k]
def thing(name):
    if name in cache: return cache[name]
    im,d=canvas(400,400)
    E=lambda b,f: d.ellipse(S(*b),fill=f,outline=INK,width=12)
    R=lambda b,r,f: d.rounded_rectangle(S(*b),r*2,fill=f,outline=INK,width=12)
    if name=='spoon':
        R((180,160,220,390),20,(200,208,220)); E((130,20,270,200),(214,222,234))
    elif name=='phone':
        R((110,30,290,370),34,(44,44,60)); R((125,60,275,330),12,(110,200,220))
    elif name=='paper':
        R((50,40,350,360),8,(255,252,240))
        E((250,70,320,140),(250,206,72))
        for x,h,c in((130,150,(66,110,180)),(230,200,(232,104,92))):
            E((x-28,h,x+28,h+56),(244,192,156)); d.line(S(x,h+56,x,300),fill=c,width=28)
        d.line(S(150,260,210,270),fill=INK,width=12)
    elif name=='balloon':
        d.line(S(200,240,185,290,215,335,195,398),fill=(240,240,240),width=10)
        E((100,10,300,245),(232,56,72)); E((140,45,180,110),(255,160,165))
    cache[name]=done(im); return cache[name]
def grad(a,b):
    t=np.linspace(0,1,H)[:,None,None]
    g=(np.array(a)*(1-t)+np.array(b)*t).astype(np.uint8)
    return Image.fromarray(np.repeat(g,W,1),'RGB')
def background(kind):
    random.seed(5)
    if kind=='room':
        im=grad((250,214,160),(226,150,120)); d=ImageDraw.Draw(im)
        d.rounded_rectangle((300,330,780,790),24,fill=(150,200,240),outline=INK,width=14)
        d.line((540,330,540,790),fill=INK,width=12); d.line((300,560,780,560),fill=INK,width=12)
        d.rectangle((0,1330,W,H),fill=(120,78,70)); d.line((0,1330,W,1330),fill=INK,width=10)
    else:
        sky={'rain':((60,72,100),(120,132,150)),'ruin':((70,30,52),(232,120,72)),'night':((14,16,44),(70,60,110))}[kind]
        im=grad(*sky); d=ImageDraw.Draw(im)
        for i in range(9):
            x=i*130-30; top=random.randint(520,950); lean=random.randint(-60,60) if kind=='ruin' else 0
            d.polygon([(x,1330),(x+lean,top),(x+120+lean,top+(70 if kind=='ruin' else 0)),(x+120,1330)],fill=(36,30,54))
            for y in range(top+110,1250,90):
                for wx in(25,75):
                    if random.random()<.35: d.rectangle((x+wx,y,x+wx+22,y+34),fill=(250,206,110))
        d.rectangle((0,1330,W,H),fill=(44,38,58))
        if kind=='ruin':
            for _ in range(14):
                x,y=random.randint(0,W),random.randint(1340,1800); p=[(x,y)]
                for _ in range(4): x+=random.randint(-70,70); y+=random.randint(10,60); p.append((x,y))
                d.line(p,fill=(14,10,22),width=8)
    return im
# day, background, seconds, people(kind,x,mood), prop(name,x,y,mode), captions
SC=[
 (1,'room',11,[('dad',540,'shock')],('spoon',850,1120,'drop'),['Утром Марк уронил ложку.','Ложка пробила пол.','Она весила на килограмм больше, чем вчера.']),
 (3,'room',11,[('dad',300,'calm'),('girl',760,'strain')],('phone',760,1180,'sink'),['На третий день стало ясно: тяжелеют все вещи.','Каждый день на один килограмм.','Лея не смогла удержать телефон.']),
 (7,'rain',11,[('dad',300,'shock'),('girl',760,'sad')],None,['Через неделю пошёл дождь.','Каждая капля весила семь килограммов.','К вечеру в городе не осталось целых крыш.']),
 (30,'ruin',12,[('dad',320,'strain'),('girl',760,'sad')],None,['На тридцатый день одежда стала бронёй.','Двери больше никто не мог открыть.','Мосты рухнули под собственным весом.']),
 (45,'night',14,[('dad',300,'strain'),('girl',780,'happy')],('paper',540,1120,'lift'),['Лея нарисовала папе подарок.','Листок весил сорок пять килограммов.','Марк всё равно держал его в руках.','Всю ночь.']),
 (46,'night',13,[('dad',300,'shock'),('girl',780,'happy')],('balloon',540,1100,'rise'),['А утром случилось странное.','Воздушный шарик Леи полетел вверх.','Одна вещь в мире стала легче.','Продолжение следует...']),
]
def wrap(d,t,f,mw):
    out=['']
    for w in t.split():
        n=(out[-1]+' '+w).strip()
        if d.textlength(n,font=f)>mw and out[-1]: out.append(w)
        else: out[-1]=n
    return out
BG={k:background(k) for k in('room','rain','ruin','night')}
FB,FD,FC=font(56),font(110,900),font(40,700)
def frame(i,t):
    day,bg,dur,ppl,prop,caps=SC[i]
    im=BG[bg].copy()
    part=dur/len(caps); ci=min(int(t/part),len(caps)-1); ct=t-ci*part
    for n,(kind,x,mood) in enumerate(ppl):
        blink=(t+n*1.7)%3.4<.13
        talk=n==ci%len(ppl) and ct<1.4 and int(t*7)%2==0
        sp=person(kind,mood,blink,talk)
        sc=1.0 if kind=='dad' else .78
        if sc!=1:
            key=('s',kind,mood,blink,talk)
            if key not in cache: cache[key]=sp.resize((int(520*sc),int(860*sc)),Image.LANCZOS)
            sp=cache[key]
        sag=int(min(day,40)/2) if mood in('strain','sad') else 0
        y=1360-sp.height+int(math.sin(t*2.4+n)*7)+sag
        sh=int(math.sin(t*38)*3) if mood=='strain' else 0
        im.paste(sp,(int(x-sp.width/2)+sh,y),sp)
    d=ImageDraw.Draw(im,'RGBA')
    if prop:
        name,x,y,mode=prop; p=thing(name)
        if mode=='drop':
            q=max(0,t-part); y=min(1400,y+q*q*900)
            if q>.6:
                d.ellipse((x-150,1370,x+150,1460),fill=(30,18,24,255))
                for a in range(7):
                    an=a*math.pi/6; d.line((x,1410,x+math.cos(an+math.pi)*230,1410+math.sin(an+math.pi)*110),fill=INK,width=10)
                y=1410
        elif mode=='sink': y=min(1370,y+max(0,t-2*part)*260)
        elif mode=='lift': y=y+math.sin(t*1.6)*25
        elif mode=='rise': y=y-max(0,t-part)**1.7*42
        if not(mode=='drop' and y>=1410):
            q=p.resize((240,240),Image.LANCZOS); im.paste(q,(int(x-120),int(y-120)),q)
    if bg=='rain':
        r=random.Random(1)
        for k in range(45):
            x=r.randint(0,W); y=(r.randint(0,1500)+t*(1300+r.randint(0,500)))%1500
            d.ellipse((x-11,y-20,x+11,y+24),fill=(160,205,255,235),outline=(30,40,70),width=3)
    d.rounded_rectangle((290,150,790,300),48,fill=(20,14,30,225))
    d.text((540,225),f'ДЕНЬ {day}',font=FD,fill=(255,214,80),anchor='mm')
    d.text((540,340),f'всё тяжелее на {day} кг',font=FC,fill='white',anchor='mm',stroke_width=4,stroke_fill=INK)
    lines=wrap(d,caps[ci],FB,820)
    top=1440; h=len(lines)*74+50
    d.rounded_rectangle((70,top,950,top+h),36,fill=(16,12,26,222))
    for j,l in enumerate(lines): d.text((510,top+62+j*74),l,font=FB,fill='white',anchor='mm')
    z=max(0,1-min(t,dur-t)/.25)
    if z: d.rectangle((0,0,W,H),fill=(0,0,0,int(255*z)))
    return im.convert('RGB')
def sound():
    sr=44100; total=sum(s[2] for s in SC); t=np.arange(int(sr*total))/sr
    a=.07*np.sin(2*np.pi*55*t)+.045*np.sin(2*np.pi*82.4*t)*(1+np.sin(2*np.pi*.13*t))/2+.025*np.sin(2*np.pi*130.8*t)*(1+np.sin(2*np.pi*.07*t))/2
    at=0
    for s in SC:
        u=t[:int(sr*1.2)]; hit=.55*np.sin(2*np.pi*(70-25*u)*u)*np.exp(-4*u)
        i=int(at*sr); a[i:i+len(u)]+=hit; at+=s[2]
    with wave.open('a.wav','wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
if sys.argv[1]=='stills':
    sheet=Image.new('RGB',(360*6,640))
    for i,s in enumerate(SC): sheet.paste(frame(i,s[2]*.62).resize((360,640)),(360*i,0))
    sheet.save('stills.png')
else:
    sound()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','a.wav','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart','den1_tmp.mp4'],stdin=subprocess.PIPE)
    for i,s in enumerate(SC):
        for k in range(s[2]*FPS): p.stdin.write(frame(i,k/FPS).tobytes())
    p.stdin.close(); assert p.wait()==0
    import os; os.replace('den1_tmp.mp4','Vse tyazheleet seriya 1.mp4')
