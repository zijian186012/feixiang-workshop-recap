"""配乐主旋律 demo（给 Suno 做 Cover 用）：D 大调 120BPM 4/4，每小节 2s。
用法：python3 compose_theme.py <输出目录>
改 SECT 让段落小节数对齐本片脚本（钩子/交代/铺垫/高点/人声铺底/收尾/落版）。
输出 主旋律demo_D大调120BPM.wav + 主旋律demo.mid。音色是简单合成，只用来定旋律、和声、段落。"""
import sys
import numpy as np, struct, wave
SR=44100; BPM=120; BEAT=60/BPM; BAR=4*BEAT
N={'A4':69,'B4':71,'C#5':73,'D5':74,'E5':76,'F#5':78,'G5':79,'A5':81,'B5':83,'C#6':85,'D6':86}
e,q,h,w=0.5,1,2,4
THEME=[ # 8 小节主题（音名, 拍长）
 [('F#5',e),('F#5',e),('A5',q),('F#5',e),('E5',e),('D5',q)],
 [('E5',e),('E5',e),('A5',q),('G5',e),('F#5',e),('E5',q)],
 [('D5',e),('F#5',e),('B5',q),('A5',e),('F#5',e),('D5',q)],
 [('E5',e),('F#5',e),('G5',q),('F#5',q),('E5',q)],
 [('F#5',e),('F#5',e),('A5',q),('F#5',e),('E5',e),('D5',q)],
 [('E5',e),('E5',e),('A5',q),('B5',e),('A5',e),('E5',q)],
 [('D5',e),('E5',e),('G5',q),('B5',q),('A5',q)],
 [('A5',q),('G5',e),('F#5',e),('E5',h)]]
CH=[['D',50,[62,66,69]],['A',45,[61,64,69]],['Bm',47,[62,66,71]],['G',43,[62,67,71]],
    ['D',50,[62,66,69]],['A',45,[61,64,69]],['G',43,[62,67,71]],['A',45,[61,64,69]]]
# 段落：(名称, 起始小节, 小节数, lead音色/None, pad, bass, drums, 力度)
SECT=[('钩子',0,3,'bell',1,0,0,.8),('交代/讲师甲',3,8,'bell',1,1,0,.6),
      ('A老师·第一版(铺垫)',11,4,'piano',1,1,1,.7),('A老师·优化版(高点)',15,8,'pluck',1,1,2,1.0),
      ('B老师/C老师(人声下)',23,14,None,1,1,1,.55),('收尾',37,7,'bell',1,1,0,.8),('落版',44,1,'end',1,1,0,.7)]
T=45*BAR+2; L=int(T*SR); mix=np.zeros(L)
midi=[]  # (start_beat, dur_beat, note, vel, ch)
def env(n,a=.005,d=1.5):
    t=np.arange(n)/SR; return np.minimum(t/a,1)*np.exp(-t/d)
def tone(f,dur,kind,v):
    n=int(dur*SR); t=np.arange(n)/SR
    if kind=='bell': s=np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*3); s*=env(n,.003,1.2)
    elif kind=='piano': s=sum(np.sin(2*np.pi*f*k*t)/k**1.5 for k in range(1,6)); s*=env(n,.004,.9)
    elif kind=='pluck': s=sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*k*3)/k for k in range(1,7)); s*=env(n,.002,.5)
    elif kind=='bass': s=np.sin(2*np.pi*f*t)+.3*np.sin(4*np.pi*f*t); s*=np.minimum(t/.01,1)*np.exp(-t/1.2)
    elif kind=='pad': s=sum(np.sin(2*np.pi*f*(1+dd)*t) for dd in(-.004,0,.004))/3; s*=np.minimum(t/.4,1)*np.minimum((dur-t)/.3,1).clip(0)
    return s*v
def put(t0,s):
    i=int(t0*SR); j=min(L,i+len(s)); mix[i:j]+=s[:j-i]
def hz(m): return 440*2**((m-69)/12)
def noise(n,d): return np.random.randn(n)*np.exp(-np.arange(n)/SR/d)
for name,b0,nb,lead,pad,bass,dr,vel in SECT:
    for b in range(b0,b0+nb):
        k=(b-b0)%8; t0=b*BAR; cname,broot,chord=CH[k]
        if lead=='end':
            put(t0,tone(hz(74),3.5,'bell',.5*vel)); put(t0,tone(hz(81),3.5,'bell',.3*vel)); midi+=[(b*4,4,74,90,0),(b*4,4,81,80,0)]
        elif lead:
            if name=='钩子' and k==2: put(t0,tone(hz(69),BAR,'bell',.4)); midi.append((b*4,4,69,80,0))
            else:
                bt=0
                for nm,d in THEME[k]:
                    put(t0+bt*BEAT,tone(hz(N[nm]),d*BEAT+.4,lead,.35*vel)); midi.append((b*4+bt,d,N[nm],int(100*vel),0)); bt+=d
        if pad:
            for m in chord: put(t0,tone(hz(m),BAR,'pad',.07*(vel+.3))); midi.append((b*4,4,m,60,1))
        if bass:
            for bt in (0,2.5) if dr==2 else (0,):
                put(t0+bt*BEAT,tone(hz(broot-12 if broot>48 else broot),(2 if bt==0 else 1.5)*BEAT,'bass',.35)); midi.append((b*4+bt,2 if bt==0 else 1.5,broot-12 if broot>48 else broot,90,2))
        if dr:
            for bt in range(4):
                kick=np.sin(2*np.pi*np.cumsum(np.linspace(120,45,int(.25*SR)))/SR)*np.exp(-np.arange(int(.25*SR))/SR/.08)
                if dr==2 or bt in (0,2): put(t0+bt*BEAT,kick*.6)
                if bt in (1,3): put(t0+bt*BEAT,noise(int(.15*SR),.04)*(.18 if dr==2 else .1))
                for hh in (0,.5): put(t0+(bt+hh)*BEAT,noise(int(.05*SR),.01)*.05)
mix=mix/np.max(np.abs(mix))*.89
import os; D=(sys.argv[1] if len(sys.argv)>1 else ".").rstrip("/")+"/"; os.makedirs(D,exist_ok=True)
with wave.open(D+"主旋律demo_D大调120BPM.wav","wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix*32767).astype('<i2').tobytes())
# MIDI (type 1 简写为单轨多通道)
def vlq(x):
    o=[x&0x7f]; x>>=7
    while x: o.insert(0,(x&0x7f)|0x80); x>>=7
    return bytes(o)
TPB=480; ev=[]
for sb,db,n,v,c in midi: ev+=[(int(sb*TPB),0x90|c,n,v),(int((sb+db)*TPB)-1,0x80|c,n,0)]
ev.sort(key=lambda x:(x[0],x[1]&0xF0==0x90)); trk=bytearray(b'\x00\xff\x51\x03'+(500000).to_bytes(3,'big')); last=0
for tk,st,n,v in ev: trk+=vlq(tk-last)+bytes([st,n,v]); last=tk
trk+=b'\x00\xff\x2f\x00'
open(D+"主旋律demo.mid","wb").write(b'MThd'+struct.pack('>IHHH',6,0,1,TPB)+b'MTrk'+struct.pack('>I',len(trk))+trk)
for s in SECT: print(f"{s[0]:<18} 小节{s[1]+1:>2}-{s[1]+s[2]:<2}  {s[1]*BAR:5.1f}s–{(s[1]+s[2])*BAR:5.1f}s")
