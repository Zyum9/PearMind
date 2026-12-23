"""Build one vertical episode from episode.json.  python story.py stills | full"""
import json, math, random, subprocess, sys, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
src=open('make.py').read()
exec(src.split('def person')[0])
exec('def grad'+src.split('def grad')[1].split('# day, background')[0])
SKIN=(240,196,160); WHITE=(255,255,255); YEL=(255,206,60); RED=(255,70,80)
COLORS={'teal':((36,160,150),(24,116,110)),'yellow':((242,192,46),(190,146,24)),'red':((214,76,72),(160,50,52)),'blue':((66,116,200),(44,82,150)),'violet':((134,98,200),(98,68,152))}
SHOTS={'phone','face','hero','door','choice'}; FX={'none','rain','snow','ash','cracks'}; MOODS={'calm','shock','strain','sad'}
EP=json.load(open('episode.json',encoding='utf-8'))
SC=EP['scenes']
assert 3<=len(SC)<=40, 'scenes: 3..40'
for n,s in enumerate(SC):
    assert s['shot'] in SHOTS, f'scene {n}: shot'
    assert s.get('fx','none') in FX, f'scene {n}: fx'
    assert s.get('mood','calm') in MOODS, f'scene {n}: mood'
    assert s.get('bg','room') in {'room','night','rain','ruin'}, f'scene {n}: bg'
    assert s['captions'] and all(c.strip() for c in s['captions']), f'scene {n}: captions'
HOOD,HOOD2=COLORS[EP.get('hoodie','teal')]
hero_src=open('voiced.py',encoding='utf-8').read()
exec('def hero'+hero_src.split('def hero')[1].split('def phone(')[0])
def fit(d,text,size,width,w=900):
    f=font(size,w)
    while d.textlength(text,font=f)>width and size>22: size-=3; f=font(size,w)
    return f
ROOM=grad((38,34,66),(20,16,34)); d=ImageDraw.Draw(ROOM)
d.rounded_rectangle((250,330,830,900),20,fill=(28,44,86),outline=INK,width=16)
random.seed(3)
for _ in range(60):
    x,y=random.randint(280,780),random.randint(600,860); d.rectangle((x,y,x+20,y+28),fill=(246,200,100))
d.line((540,330,540,900),fill=INK,width=14); d.rectangle((0,1400,1080,1920),fill=(34,26,44))
BGS={'room':ROOM,'night':background('night'),'rain':background('rain'),'ruin':background('ruin')}
def phone(big,col,lines):
    k=('p',big,col,tuple(lines))
    if k in cache: return cache[k]
    im=Image.new('RGBA',(620,1000),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((60,0,560,940),70,fill=(16,16,28),outline=INK,width=12)
    d.rounded_rectangle((85,30,535,910),48,fill=(28,32,58))
    d.text((310,190),big,font=fit(d,big,120,420),fill=col,anchor='mm')
    for i,l in enumerate(lines[:4]):
        d.rounded_rectangle((115,320+i*130,505,425+i*130),28,fill=(48,54,92))
        d.text((310,372+i*130),l,font=fit(d,l,38,360,800),fill=WHITE,anchor='mm')
    for x in(20,520):
        d.rounded_rectangle((x,620,x+80,1000),40,fill=HOOD,outline=INK,width=10)
        d.ellipse((x-5,570,x+85,690),fill=SKIN,outline=INK,width=10)
    cache[k]=im; return im
def put(im,sp,cx,cy,s=1.0):
    if s!=1: sp=sp.resize((int(sp.width*s),int(sp.height*s)),Image.BILINEAR)
    im.paste(sp,(int(cx-sp.width/2),int(cy-sp.height/2)),sp)
def chunks(c):
    words=[]; on=False
    for w in c.split():
        if w.startswith('*'): on=True
        words.append((w.replace('*',''),on))
        if '*' in w[1:]: on=False
    return [words[i:i+2] for i in range(0,len(words),2)]
def say(text):
    if os.environ.get('FAKE_TTS') or sys.argv[1]=='stills': return np.zeros(int(44100*(.3+.065*len(text))))
    subprocess.run([sys.executable,'-m','piper','-m','ru_RU-dmitri-medium','-f','v.wav'],input=text.encode(),check=True)
    raw=subprocess.run(['ffmpeg','-loglevel','error','-i','v.wav','-ar','44100','-ac','1','-f','s16le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,'<i2').astype(float)/32768
TL=[]; VOICE=[]
for s in SC:
    t=.3; ev=[]; vo=[]
    for c in s['captions']:
        x=say(c.replace('*','')); vo.append((t,x)); dur=len(x)/44100
        ch=chunks(c); total=sum(len(w)+1 for g in ch for w,_ in g); at=t
        for g in ch:
            ev.append((at,g)); at+=dur*sum(len(w)+1 for w,_ in g)/total
        t+=dur+.25
    VOICE.append(vo); TL.append((ev,int((t+.45)*30)/30))
def caption(d,ch,age):
    size=int(84*min(1,.82+age*1.6)); lines=[ch]
    if d.textlength(' '.join(w for w,_ in ch),font=font(size,900))>900: lines=[[w] for w in ch]
    for j,l in enumerate(lines):
        f=fit(d,' '.join(w for w,_ in l),size,960)
        x=540-d.textlength(' '.join(w for w,_ in l),font=f)/2
        for w,hi in l:
            d.text((x,1400+j*104),w,font=f,fill=YEL if hi else WHITE,anchor='lm',stroke_width=10,stroke_fill=(10,6,16))
            x+=d.textlength(w+' ',font=f)
def frame(i,t):
    s=SC[i]; ev,dur=TL[i]; shot=s['shot']; mood=s.get('mood','calm'); fx=s.get('fx','none')
    talk=int(t*8)%2==0 and t<dur-1; blink=t%3.1<.13; bob=math.sin(t*2.6)*8; shake=0
    im=BGS[s.get('bg','room')].copy(); d=ImageDraw.Draw(im,'RGBA')
    if shot=='phone':
        p=s.get('phone',{})
        put(im,phone(p.get('big','!'),RED if p.get('alert') else WHITE,p.get('lines',[])),540,880+bob)
    elif shot=='face':
        put(im,hero(mood,blink,talk),540,1190+bob,1.6)
    elif shot=='hero':
        put(im,hero(mood,blink,talk),540+(math.sin(t*30)*3 if mood=='strain' else 0),1000+bob)
        d=ImageDraw.Draw(im,'RGBA')
        for n,item in enumerate(s.get('items',[])[:3]):
            y=520+n*110; gone=n<len(s.get('items',[]))-1 and t>dur*.4+n*1.0
            d.rounded_rectangle((620,y,1040,y+88),26,fill=(120,30,40,235) if gone else (16,12,30,230),outline=RED if gone else YEL,width=4)
            d.text((642,y+44),item,font=fit(d,item,36,375,800),fill=WHITE,anchor='lm')
            if gone: d.line((635,y+44,1025,y+44),fill=WHITE,width=7)
    elif shot=='door':
        d.rectangle((220,420,860,1420),fill=(104,66,52),outline=INK,width=18)
        d.ellipse((760,900,810,950),fill=YEL,outline=INK,width=6)
        d.rectangle((228,1400,852,1418),fill=(255,220,140))
        if (t%1.9)<.25:
            d.text((540,640),'ТУК-ТУК',font=font(100,900),fill=WHITE,anchor='mm',stroke_width=10,stroke_fill=INK); shake=12
        if t>dur*.45: put(im,hero(mood,blink,False),250,1190,.85)
    else:
        put(im,hero(mood,blink,talk),540,930+bob,1.05)
        d=ImageDraw.Draw(im,'RGBA')
        for n,(txt,col) in enumerate(zip(s.get('choices',['ДА','НЕТ']),((40,170,110),(200,60,70)))):
            y=1570+n*130; txt=f'{n+1}  {txt}'
            d.rounded_rectangle((140,y,940,y+105),34,fill=col,outline=WHITE if int(t*2)%2==n else INK,width=7)
            d.text((540,y+52),txt,font=fit(d,txt,48,760),fill=WHITE,anchor='mm')
    d=ImageDraw.Draw(im,'RGBA'); r=random.Random(7)
    if fx=='rain':
        for k in range(38):
            x=r.randint(0,1080); y=(r.randint(0,1700)+t*(1400+r.randint(0,500)))%1700
            d.ellipse((x-13,y-26,x+13,y+28),fill=(165,205,255,235),outline=(30,40,70),width=4)
    elif fx in('snow','ash'):
        col=(245,248,255,230) if fx=='snow' else (150,140,140,220)
        for k in range(90):
            x=r.randint(0,1080)+math.sin(t+k)*30; y=(r.randint(0,1900)+t*(120+r.randint(0,160)))%1900; a=r.randint(4,12)
            d.ellipse((x-a,y-a,x+a,y+a),fill=col)
    elif fx=='cracks':
        for k in range(int(min(t,6)*2)):
            x,y=r.randint(100,980),0; pts=[(x,y)]
            for _ in range(5): x+=r.randint(-60,60); y+=r.randint(20,75); pts.append((x,y))
            d.line(pts,fill=(200,190,210),width=7)
        d.rectangle((0,0,1080,1920),fill=(255,30,40,int(35+35*math.sin(t*7)))); shake=int(3+t*2)
    if s.get('dark'): d.rectangle((0,0,1080,1920),fill=(0,0,8,int(200*min(1,s['dark']))))
    z=1+.07*t/dur
    if shot=='face': z=1+.22*min(1,t/.35)
    cw,chh=int(1080/z),int(1920/z)
    dx=(1080-cw)//2+int(math.sin(t*71)*shake); dy=(1920-chh)//2+int(math.cos(t*59)*shake)
    dx=max(0,min(dx,1080-cw)); dy=max(0,min(dy,1920-chh))
    im=im.crop((dx,dy,dx+cw,dy+chh)).resize((1080,1920),Image.BILINEAR)
    d=ImageDraw.Draw(im,'RGBA')
    clock=s.get('clock','ДЕНЬ 1')
    d.rounded_rectangle((60,110,520,190),24,fill=(10,8,20,220))
    d.text((290,150),clock,font=fit(d,clock,36,430,800),fill=WHITE,anchor='mm')
    bat=int(s.get('battery',80)); bc=RED if bat<15 else WHITE
    d.rounded_rectangle((800,110,1020,190),24,fill=(10,8,20,220))
    d.rounded_rectangle((825,132,895,168),8,outline=bc,width=4); d.rectangle((832,139,832+int(56*bat/100),161),fill=bc)
    d.text((955,150),f'{bat}%',font=font(34,800),fill=bc,anchor='mm')
    if s.get('badge'):
        f=fit(d,s['badge'],48,900); w=d.textlength(s['badge'],font=f)+80
        d.rounded_rectangle((540-w/2,215,540+w/2,305),30,fill=YEL)
        d.text((540,260),s['badge'],font=f,fill=INK,anchor='mm')
    if s.get('rule') and t>dur*.55 and shot!='choice':
        d.rounded_rectangle((90,1660,990,1760),28,fill=(10,8,20,235),outline=(80,230,240),width=5)
        d.text((540,1710),s['rule'],font=fit(d,s['rule'],42,850),fill=WHITE,anchor='mm')
    cur=[e for e in ev if e[0]<=t]
    if cur: caption(d,cur[-1][1],t-cur[-1][0])
    return im.convert('RGB')
def sound():
    sr=44100; frames=[round(x*30) for _,x in TL]; total=sum(frames)/30
    a=np.zeros(int(sr*total)+sr); t=np.arange(len(a))/sr; rng=np.random.default_rng(1)
    a+=.025*np.sin(2*np.pi*55*t)+.01*np.sin(2*np.pi*116.5*t)*(1+np.sin(2*np.pi*.11*t))
    def add(at,x):
        i=int(at*sr); x=x[:len(a)-i]; a[i:i+len(x)]+=x
    u=np.arange(int(sr*.6))/sr
    thud=.28*np.sin(2*np.pi*(80-45*u)*u)*np.exp(-6*u)
    at=0
    for s,n,vo in zip(SC,frames,VOICE):
        dur=n/30; add(at,thud)
        if s.get('fx')=='rain': add(at,.04*np.diff(rng.standard_normal(int(sr*dur)+1)))
        if s.get('fx')=='cracks' or s['shot'] in('door','choice'):
            for k in np.arange(.2,dur-.5,.85): add(at+k,thud*.45); add(at+k+.22,thud*.3)
        for o,x in vo: add(at+o,x*.95)
        at+=dur
    a=a[:int(sr*total)]
    with wave.open('b.wav','wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
if sys.argv[1]=='stills':
    cols=min(8,len(SC)); rows=math.ceil(len(SC)/cols)
    sheet=Image.new('RGB',(360*cols,640*rows))
    for i in range(len(SC)): sheet.paste(frame(i,TL[i][1]*.8).resize((360,640)),(360*(i%cols),640*(i//cols)))
    sheet.save('stills.png')
else:
    sound()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','b.wav','-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-c:a','aac','-shortest','-movflags','+faststart','episode.mp4'],stdin=subprocess.PIPE)
    for i in range(len(SC)):
        for k in range(round(TL[i][1]*30)): p.stdin.write(frame(i,k/30).tobytes())
    p.stdin.close(); assert p.wait()==0
    print('seconds',sum(x for _,x in TL))
