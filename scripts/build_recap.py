"""活动记录片合成引擎。用法：
    python3 build_recap.py <项目时间线.py> [--audio-only]

时间线文件是一个普通 Python 文件，定义下列变量（完整示例见 timeline_example.py）：
  OUT        成片路径
  WORK       工作目录（tmp/ 会建在这里）
  SPEECH     [(视频时间, 音频源, 入点, 出点, [字幕行...][, 倍速]), ...]   人声：采访原声 + 旁白；倍速 1.08–1.12 让节奏更紧
  NAMETAG_SCALE 可选，人名条整体缩放，默认 0.85；单位全称太长出画时统一改小（昌平 0.75）
  NAMETAG_POS 可选，人名条左上角 (x, y)，默认 (36, 1450)：在字幕上方、人物胸口以下，不贴脖子
  NAMETAGS   {key: (姓名, 头衔或单位)}
  TAGS       [(key, 起, 止), ...]                                人名条出现区间
  LOCATION   (地名, 日期, 起, 止)
  PANELS     {key: (作品录屏, (裁x,裁y,裁w,裁h), 面板宽, 署名)}   作品局部面板
  V          [(起, 止, 类型, 参数), ...]                          画面时间线，首尾相接
             类型 src   : (源, 入点[, 放大倍数, 中心x比例, 中心y比例])
             类型 face  : (源, 入点, 倍速[, 放大, cx, cy])        采访露脸，和加速后的原声同倍速（口型对齐）
             类型 panel : (面板key, 录屏入点, 背景现场源, 背景入点)
             类型 group : (源, 入点, 裁切"w:h:x:y", 源时长)          横版合影：慢放+定格+模糊填充+缓推
             类型 groupzoom : (源, 入点, 裁切"w:h:x:y", 源时长[, 拉远秒数])  横版合影：竖屏局部 → 缓拉成完整横幅（旧做法；现在用 scripts/groupcam.py 合成后按 src 放入）
             类型 push  : (源, 入点, 起始放大, 结束放大, 中心x比例, 中心y比例)  起止放大写成一样 = 固定构图（推荐，空镜不做推拉，见 craft §8）；不一样才是推镜
             类型 wide  : (源, 入点, 起始x, 结束x[, 前景高])         横屏被拉成竖屏的素材：先还原 16:9，前景高默认 1180，左右缓移（x 为 0–1 比例），上下用同画面虚化包框
             类型 groupmove : (横版源, 入点, 源时长, [(t, 前景宽, 中心x), ...])  横版合影关键帧运镜：放大/左右移/拉远，缓入缓出；前景宽 1080 即完整横幅，背景同画面虚化
             类型 end   : None                                     落版
  EXTRA_OVER 可选，[(PNG路径, 起, 止), ...]：额外叠加层（1080×1920 透明 PNG），如开场的活动全称字卡
  FLASH      可选，[画面时间...]：这些时间点开始的镜头加 0.3s 白闪入（转场特效，配合音效用）
  SAMPLES    可选，[(音效文件, 时间, 增益dB), ...]：外部音效素材（如 sound skill 下载的游戏音效），混进音效轨
  MUSIC      配乐文件；MUSIC_MAP [(音乐入, 音乐出), ...] 按小节拼接，依次铺满时间线
  DUCK_DB    可选，人声下配乐压低多少 dB（默认 -11）；DUCK_BRIDGE 句间停顿小于该秒数时配乐不回弹（默认 1.6）
  SFX        {"whoosh": [时间...], "pop": [时间...], "tag": [时间...], "end": 落版开始时间}
"""
import subprocess, os, sys, runpy, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack import subtitle, nametag, location, endcard, panel_assets

cfg = runpy.run_path(sys.argv[1]); g = cfg.get
T = os.path.join(cfg["WORK"], "tmp") + "/"; os.makedirs(T, exist_ok=True)
SPEECH, V, PANELS = cfg["SPEECH"], cfg["V"], cfg.get("PANELS", {})
TOTAL = V[-1][1]

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(" ".join(map(str, cmd))[:600]); print(r.stderr[-2000:]); raise SystemExit(1)

# 校验：画面首尾相接
for a, b in zip(V, V[1:]):
    if abs(a[1] - b[0]) > 1e-6: raise SystemExit(f"画面时间线断开：{a[:3]} -> {b[:3]}")

# ---------- 包装 ----------
PGEO = {}
for k, (src, (cx, cy, cw, ch), pw, cap) in PANELS.items():
    ph = int(pw * ch / cw) // 2 * 2
    PGEO[k] = (pw, ph) + panel_assets(pw, ph, cap, T + f"pu_{k}.png", T + f"po_{k}.png", T + f"pm_{k}.png")
for k, (n, t) in g("NAMETAGS", {}).items(): nametag(n, t, T + f"nt_{k}.png", scale=g("NAMETAG_SCALE", 0.85), **({"pos": cfg["NAMETAG_POS"]} if g("NAMETAG_POS") else {}))
endcard(T + "end.png")

SUBS = []  # 每句字幕按字数比例分配时长
def _sp(x): return x[5] if len(x) > 5 else 1.0
for x in SPEECH:
    v, src, a, b, lines = x[:5]; sp = _sp(x)
    tot = sum(len(l) for l in lines); t = v
    for l in lines:
        d = (b - a) / sp * len(l) / tot; SUBS.append((t, t + d, l)); t += d
for i, (s, e, l) in enumerate(SUBS):
    if len(l) > 14: print(f"[提醒] 字幕超过 14 字：{l}")
    subtitle(l, T + f"sub_{i:02d}.png")
OVER = [(T + f"sub_{i:02d}.png", s, e) for i, (s, e, l) in enumerate(SUBS)]
if g("LOCATION"):
    place, date, s, e = cfg["LOCATION"]; location(place, date, T + "loc.png"); OVER.append((T + "loc.png", s, e))
OVER += [(T + f"nt_{k}.png", s, e) for k, s, e in g("TAGS", [])]
OVER += list(g("EXTRA_OVER", []))   # 可选：[(png, 起, 止), ...] 任意叠加层（如活动全称字卡）

# ---------- 画面 ----------
def clip(i, v0, v1, kind, p):
    dur = v1 - v0; D = f"{dur + 0.2:.3f}"; out = T + f"v{i:02d}.mp4"
    if kind == "src":
        src, a = p[0], p[1]; ins = ["-ss", f"{a:.3f}", "-t", D, "-i", src]; zc = ""
        if len(p) > 2:  # 收紧景别：按中心点放大裁切
            z, cx, cy = p[2], p[3], p[4]
            zc = f"crop=iw/{z}:ih/{z}:min(max(iw*{cx}-iw/{z}/2\\,0)\\,iw-iw/{z}):min(max(ih*{cy}-ih/{z}/2\\,0)\\,ih-ih/{z}),"
        flt = f"[0:v]{zc}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,setsar=1[base]"; n_in = 1
    elif kind == "face":  # 采访露脸，随原声同倍速播放，口型对齐
        src, a, sp = p[0], p[1], p[2]; ins = ["-ss", f"{a:.3f}", "-t", f"{(dur + 0.2) * sp:.3f}", "-i", src]; zc = ""
        if len(p) > 3:
            z, cx, cy = p[3], p[4], p[5]
            zc = f"crop=iw/{z}:ih/{z}:min(max(iw*{cx}-iw/{z}/2\\,0)\\,iw-iw/{z}):min(max(ih*{cy}-ih/{z}/2\\,0)\\,ih-ih/{z}),"
        flt = f"[0:v]setpts=PTS/{sp},{zc}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,setsar=1[base]"; n_in = 1
    elif kind == "push":  # 推镜：从 z0 缓推到 z1，中心 (cx, cy) 为画面比例坐标
        src, a, z0, z1, cx, cy = p; ins = ["-ss", f"{a:.3f}", "-t", D, "-i", src]
        Z = f"({z0}+({z1}-{z0})*(3*pow(min(t/{dur:.3f}\\,1)\\,2)-2*pow(min(t/{dur:.3f}\\,1)\\,3)))"
        flt = (f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,"
               f"scale=w='2*trunc(1080*{Z}/2)':h=-2:eval=frame:flags=bicubic,"
               f"crop=1080:1920:x='(iw-1080)*{cx}':y='(ih-1920)*{cy}',setsar=1[base]"); n_in = 1
    elif kind == "panel":
        k, a, bg, ba = p; src, (cx, cy, cw, ch), _, _ = PANELS[k]; pw, ph, px, py = PGEO[k]
        ins = ["-ss", f"{ba:.3f}", "-t", D, "-i", bg, "-ss", f"{a:.3f}", "-t", D, "-i", src,
               "-loop", "1", "-t", D, "-i", T + f"pu_{k}.png", "-loop", "1", "-t", D, "-i", T + f"pm_{k}.png", "-loop", "1", "-t", D, "-i", T + f"po_{k}.png"]
        flt = (f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,setsar=1,boxblur=6:1,eq=brightness=-0.06:saturation=0.9[bgv];"
               f"[1:v]crop={cw}:{ch}:{cx}:{cy},scale={pw}:{ph}:flags=lanczos,fps=30,format=rgba[pv];[3:v]format=gray,scale={pw}:{ph}[pm];[pv][pm]alphamerge[pr];"
               f"[bgv][2:v]overlay=0:0[b1];[b1][pr]overlay={px}:{py}[b2];[b2][4:v]overlay=0:0,setsar=1[base]"); n_in = 5
    elif kind == "group":  # 横版短合影：慢放 0.5x + 定格 + 背景模糊填充 + 缓推
        src, a, crop, sdur = p
        ins = ["-ss", f"{a:.3f}", "-t", f"{sdur}", "-i", src]
        flt = (f"[0:v]crop={crop},setpts=2.0*PTS,fps=30,tpad=stop_mode=clone:stop_duration={dur:.2f},split[a][b];"
               "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,eq=brightness=-0.05[bgv];"
               "[b]scale=1080:-2,zoompan=z='min(1+0.0012*on,1.12)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x608:fps=30[fg];"
               "[bgv][fg]overlay=0:(H-h)/2,setsar=1[base]"); n_in = 1
    elif kind == "groupzoom":  # 横版合影：先竖屏满画幅看局部，再缓缓拉远成完整横幅（背景模糊填充）
        src, a, crop, sdur = p[:4]; zt = p[4] if len(p) > 4 else 3.2
        cw, ch = [int(x) for x in crop.split(":")[:2]]; w0 = int(cw * 1920 / ch) // 2 * 2
        ease = f"(3*pow(min(t/{zt}\\,1)\\,2)-2*pow(min(t/{zt}\\,1)\\,3))"
        ins = ["-ss", f"{a:.3f}", "-t", f"{sdur}", "-i", src]
        flt = (f"[0:v]crop={crop},setpts=2.0*PTS,fps=30,tpad=stop_mode=clone:stop_duration={dur:.2f},split[a][b];"
               "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,eq=brightness=-0.05[bgv];"
               f"[b]scale=w='2*trunc((1080+({w0}-1080)*(1-{ease}))/2)':h=-2:eval=frame:flags=bicubic[fg];"
               "[bgv][fg]overlay=x='(W-w)/2':y='(H-h)/2':eval=frame,setsar=1[base]"); n_in = 1
    elif kind == "wide":  # 横屏素材（粗剪里被拉成竖屏）：还原 16:9 → 左右缓移 + 上下虚化包框
        src, a, x0, x1 = p[:4]; fh = p[4] if len(p) > 4 else 1180
        ins = ["-ss", f"{a:.3f}", "-t", D, "-i", src]
        E = f"(3*pow(min(t/{dur:.3f}\\,1)\\,2)-2*pow(min(t/{dur:.3f}\\,1)\\,3))"
        flt = (f"[0:v]scale=1920:1080:flags=lanczos,setsar=1,fps=30,split[a][b];"
               "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:2,eq=brightness=-0.10:saturation=0.85[bgv];"
               f"[b]scale=-2:{fh}:flags=lanczos,crop=1080:{fh}:x='(iw-1080)*({x0}+({x1}-{x0})*{E})':y=0[fg];"
               f"[bgv][fg]overlay=0:{(1920 - fh) // 2},setsar=1[base]"); n_in = 1
    elif kind == "groupmove":  # 横版合影：按关键帧 (t, 前景宽, 视窗中心x) 做放大/平移/拉远，慢放 0.5x，尾部定格
        src, a, sdur, K = p
        def kf(i):  # 第 i 维的分段缓动表达式
            e = f"{K[-1][i]}"
            for (t0, *v0), (t1, *v1) in reversed(list(zip(K, K[1:]))):
                u = f"((t-{t0})/{t1 - t0})"; sm = f"(3*pow({u}\\,2)-2*pow({u}\\,3))"
                e = f"if(lt(t\\,{t1})\\,{v0[i-1]}+({v1[i-1]}-{v0[i-1]})*{sm}\\,{e})"
            return f"if(lt(t\\,{K[0][0]})\\,{K[0][i]}\\,{e})"
        Wx, Cx = kf(1), kf(2)
        ins = ["-ss", f"{a:.3f}", "-t", f"{sdur}", "-i", src]
        flt = (f"[0:v]scale=1920:1080,setpts=2.0*PTS,fps=30,tpad=stop_mode=clone:stop_duration={dur:.2f},split[a][b];"
               "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,eq=brightness=-0.06[bgv];"
               f"[b]scale=w='2*trunc(({Wx})/2)':h=-2:eval=frame:flags=bicubic[fg];"
               f"[bgv][fg]overlay=x='min(0\\,max(W-w\\,W/2-({Cx})*w))':y='(H-h)/2':eval=frame,setsar=1[base]"); n_in = 1
    elif kind == "end":
        ins = ["-loop", "1", "-t", D, "-i", T + "end.png"]; flt = "[0:v]fps=30,format=yuv420p,setsar=1[base]"; n_in = 1
    else: raise SystemExit(f"未知画面类型 {kind}")
    last = "base"
    if any(abs(v0 - f) < 1e-3 for f in g("FLASH", [])):
        flt += ";[base]fade=t=in:st=0:d=0.3:color=white[fl]"; last = "fl"
    for png, s, e in OVER:  # 只叠加落在本片段内的元素
        if e <= v0 or s >= v1: continue
        ls, le = max(s, v0) - v0, min(e, v1) - v0
        ins += ["-loop", "1", "-t", D, "-i", png]
        flt += f";[{last}][{n_in}:v]overlay=0:0:enable='between(t,{ls:.3f},{le:.3f})'[o{n_in}]"; last = f"o{n_in}"; n_in += 1
    flt += f";[{last}]format=yuv420p,trim=duration={dur:.3f},setpts=PTS-STARTPTS[out]"
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", flt, "-map", "[out]", "-an",
         "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", "30", out])
    return out

if os.environ.get("ONLY"):  # 只重渲指定镜头：ONLY=1,13,14 → build/tmp/vNN.mp4，用于局部修改后逐帧拼回
    for i in map(int, os.environ["ONLY"].split(",")):
        v0, v1, k, p = V[i]; print(i, v0, v1, k, clip(i, v0, v1, k, p), flush=True)
    raise SystemExit
if "--audio-only" not in sys.argv:
    parts = []
    for i, (v0, v1, k, p) in enumerate(V):
        print(f"clip {i:02d} {v0:6.2f}-{v1:6.2f} {k}", flush=True); parts.append(clip(i, v0, v1, k, p))
    with open(T + "concat.txt", "w") as f:
        for x in parts: f.write(f"file '{x}'\n")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", T + "concat.txt", "-c", "copy", T + "video.mp4"])

# ---------- 人声：每段单独响度归一到 -16 LUFS 后按时间放置 ----------
sp_in, sp_f = [], []
SG = g("SPEECH_GAIN") or [0] * len(SPEECH)   # 可选：逐句补偿 dB（短句 loudnorm 不准，测 speech.wav 后填）
for j, x in enumerate(SPEECH):
    v, src, a, b = x[:4]; sp = _sp(x); dd = (b - a) / sp
    sp_in += ["-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", src]
    sp_f.append(f"[{j}:a]aresample=48000,aformat=channel_layouts=mono,atempo={sp},afade=t=in:d=0.03,afade=t=out:st={dd - 0.08:.3f}:d=0.08,"
                f"loudnorm=I=-16:TP=-2:LRA=7,aresample=48000,volume={SG[j]}dB,alimiter=limit=0.84:level=false:attack=3:release=60,aresample=48000,adelay={int(v * 1000)}|{int(v * 1000)}[s{j}]")
n = len(SPEECH)
run(["ffmpeg", "-v", "error", "-y", *sp_in, "-filter_complex",
     ";".join(sp_f) + ";" + "".join(f"[s{j}]" for j in range(n)) + f"amix=inputs={n}:normalize=0,apad=whole_dur={TOTAL}[speech]",
     "-map", "[speech]", "-ac", "2", "-ar", "48000", T + "speech.wav"])

# ---------- 配乐：按小节拼接（每段 +0.03s 抵消 30ms 交叉淡化） ----------
M, MAP = cfg["MUSIC"], cfg["MUSIC_MAP"]
m_in, m_f = [], []
for j, (a, b) in enumerate(MAP):
    m_in += ["-ss", f"{a:.3f}", "-to", f"{b + 0.03:.3f}", "-i", M]; m_f.append(f"[{j}:a]aresample=48000[m{j}]")
chain = "[m0]"
for j in range(1, len(MAP)):
    m_f.append(f"{chain}[m{j}]acrossfade=d=0.03:c1=tri:c2=tri[c{j}]"); chain = f"[c{j}]"
m_f.append(f"{chain}apad,atrim=0:{TOTAL},afade=t=out:st={TOTAL - 0.4}:d=0.4[music]")
run(["ffmpeg", "-v", "error", "-y", *m_in, "-filter_complex", ";".join(m_f), "-map", "[music]", T + "music.wav"])

# ---------- 音效（合成，不依赖外部素材） ----------
SR = 48000; sfx = np.zeros(int(TOTAL * SR) + SR * 3)
def put(t, s):
    i = int(t * SR); sfx[i:i + len(s)] += s[:len(sfx) - i]
def whoosh(d=0.7):
    from scipy.signal import butter, sosfilt
    n_ = int(d * SR); x = np.random.randn(n_); env = np.sin(np.linspace(0, np.pi, n_)) ** 2; o = np.zeros(n_)
    for k in range(0, n_, 2400):
        f = 400 + 5000 * (k / n_); o[k:k + 2400] = sosfilt(butter(2, [f * 0.6, f * 1.4], "band", fs=SR, output="sos"), x[k:k + 2400])
    return o * env * 0.35
def pop(f=880, d=0.12):
    t = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t * 35) * 0.18
def bell(f, d=2.2, a=0.10):
    t = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4)) * np.exp(-t * 2.2) * a
S = g("SFX", {})
for t in S.get("whoosh", []): put(t - 0.45, whoosh())       # 硬切前 0.45s 起
for t in S.get("pop", []): put(t, pop(980))                  # 作品面板出现
for t in S.get("tag", []): put(t, pop(1320, 0.09))           # 人名条出现
if "end" in S:                                               # 落版：D 大调铃音琶音 + 轻低音
    for k, f in enumerate((587.33, 739.99, 880.0, 1174.66)): put(S["end"] + 0.07 * k, bell(f))
    t_ = np.arange(int(1.2 * SR)) / SR; put(S["end"], np.sin(2 * np.pi * 73.4 * t_) * np.exp(-t_ * 3.5) * 0.22)
for path, t, gdb in g("SAMPLES", []):                      # 外部音效素材
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    put(t, np.frombuffer(raw, "<i2").astype(float) / 32768 * 10 ** (gdb / 20))
with wave.open(T + "sfx.wav", "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(sfx, -1, 1) * 32767).astype("<i2").tobytes())

# ---------- 混音：配乐被人声压低，整片 -14 LUFS / -1 dBTP ----------
# 配乐包络：人声区间（间隔 < DUCK_BRIDGE 秒的合并，句间停顿不回弹）内压低 DUCK_DB，前 0.35s 缓降、后 0.9s 缓升（余弦曲线）
DUCK_DB, BRIDGE = g("DUCK_DB", -11.0), g("DUCK_BRIDGE", 1.6)
iv = sorted((x[0], x[0] + (x[3] - x[2]) / _sp(x)) for x in SPEECH); mg = []
for s0, e0 in iv:
    if mg and s0 - mg[-1][1] < BRIDGE: mg[-1][1] = max(mg[-1][1], e0)
    else: mg.append([s0, e0])
with wave.open(T + "music.wav") as f:
    nch, msr = f.getnchannels(), f.getframerate(); mus = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float).reshape(-1, nch)
tt = np.arange(len(mus)) / msr; lo = 10 ** (DUCK_DB / 20); gain = np.ones(len(mus))
def ramp(x): return 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))
for s0, e0 in mg:
    d = np.zeros(len(mus)); d = np.maximum(d, ramp((tt - (s0 - 0.35)) / 0.35) * (tt <= e0)); d = np.maximum(d, (1 - ramp((tt - e0) / 0.9)) * (tt > e0))
    gain = np.minimum(gain, 1 - (1 - lo) * d)
mus = mus * gain[:, None] * 10 ** (-3 / 20)
with wave.open(T + "music_duck.wav", "wb") as f:
    f.setnchannels(nch); f.setsampwidth(2); f.setframerate(msr); f.writeframes(np.clip(mus, -32768, 32767).astype("<i2").tobytes())
run(["ffmpeg", "-v", "error", "-y", "-i", T + "speech.wav", "-i", T + "music_duck.wav", "-i", T + "sfx.wav", "-filter_complex",
     f"[1:a]aformat=channel_layouts=stereo[mu];[2:a]aformat=channel_layouts=stereo,atrim=0:{TOTAL}[fx];[0:a][mu][fx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1:LRA=9[mix]",
     "-map", "[mix]", "-ar", "48000", T + "mix.wav"])
run(["ffmpeg", "-v", "error", "-y", "-i", T + "video.mp4", "-i", T + "mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
     "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", cfg["OUT"]])
print("done", cfg["OUT"])
