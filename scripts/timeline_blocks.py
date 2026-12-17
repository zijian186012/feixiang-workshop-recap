"""时间线示例（推荐用这一版起步）：2026.12 北京昌平 · 思政课教师 AI 教学应用培训，定稿 v4/v5，90.1s。

和 timeline_example.py（儋州，手排绝对时间）的区别：这里按「段落 BLOCKS」写，时间自动算出来。
  - 每段写 speech（原声/旁白按句排）和 shots（镜头，时长 None = 铺满到本段结束）；
  - 镜头切点自动吸附到配乐拍点（BEAT、PH 由配乐结尾 end.txt 推出）；
  - 原声倍速按每人语速自动算（TARGET_RATE，限制在 SPD_MIN–SPD_MAX）；
  - face 镜头在每个原声拼接点自动切开，各小段按「重叠最长的那句原声」算画面入点，口型自动对齐；
    奇数小段放大 1.1 倍遮跳切；
  - "push" 用 S() 写成起止同倍数 = 固定构图，不做推拉（见 craft.md §8）。
原声切点放在 asr/q/final.json：{key: [源, [[入,出], ...]]}，每段都是逐句核对过尾音的。
新项目复制本文件，改路径、IV、NAMETAGS、PANELS、BLOCKS。配乐与音效另由 MUSIC_MAP/SFX 指定（格式见 timeline_example.py）。
"""
import glob, json, os
P = "~/Documents/12.10 北京昌平/"
SRCP = "/Volumes/素材盘/12.10北京昌平/"            # 粗剪素材所在
W = P + "_work/"; WORK = W + "build/"; VER = os.environ.get("VER", "v5")
OUT = W + f"北京昌平工作坊_{VER}.mp4"
VSPD = 1.04
B = lambda cat, k: glob.glob(SRCP + f"空镜粗剪/{cat}/{k}_*.mp4")[0]
D_, H_, L_ = (lambda k: B("大场面", k)), (lambda k: B("手部屏幕操作", k)), (lambda k: B("主讲原声", k))
IVF = lambda k: glob.glob(SRCP + f"专访粗剪/{k}_*.mp4")[0]
VO, REC = W + "vo/", W + "works/"
IV = {"li": IVF("01"), "qiu": IVF("02"), "yang": IVF("03"), "cl": L_("07"), "cl3": L_("03"), "cl4": L_("04")}
# 人名条：单位写正式全称，头衔只写到学段（不写年级）
NAMETAGS = {"qiu": ("D老师", "某某大学附属中学昌平学校 初中道德与法治教师"),
            "yang": ("E老师", "昌平区某某小学 小学道德与法治教师"),
            "li": ("F老师", "某附中昌平学校 初中道德与法治教师"),
            "cl": ("讲师乙", "飞象老师AI工作坊 讲师"), "cl3": ("讲师乙", "飞象老师AI工作坊 讲师")}
NAMETAG_POS = (60, 1450)
NAMETAG_SCALE = 0.75   # 单位写全后最长一条 943px，0.85 会出画；全片统一缩
PANELS = {"qcover": (REC + "qiu_cover.mp4", (0, 0, 1920, 1080), 1000, "D老师作品 · 田垄耕读 · 知行合一"),
          "qroute": (REC + "qiu_route.mp4", (0, 0, 1920, 1080), 1000, "D老师作品 · 田垄耕读 · 知行合一"),
          "qdrag": (REC + "qiu_drag.mp4", (0, 0, 1920, 1080), 1000, "D老师作品 · 田垄耕读 · 知行合一"),
          "ycover": (REC + "yang_cover.mp4", (1000, 140, 900, 1000), 820, "E老师作品 · 南口·红色起点｜沉浸式寻访"),
          "ystart": (REC + "yang_start.mp4", (1000, 160, 900, 980), 820, "E老师作品 · 南口·红色起点｜沉浸式寻访"),
          "wnk": (REC + "wall/w_nankou.mp4", (0, 0, 1600, 1008), 960, "“红色赓续”中共南口特支研学学情调研"),
          "wsl": (REC + "wall/w_shisanling.mp4", (0, 0, 1600, 898), 960, "走进明十三陵：在古迹中读懂明史"),
          "wls": (REC + "wall/w_lieshi.mp4", (0, 0, 1600, 948), 960, "红色赓续 · 初心铸魂——昌平烈士陵园研学互动课件"),
          "wbf": (REC + "wall/w_baifu.mp4", (0, 0, 1600, 1014), 960, "白浮泉 · 大运河之源｜小学道德与法治互动课件"),
          "wlx": (REC + "wall/w_liangshan.mp4", (0, 0, 1600, 898), 960, "两山寻迹·生态践行——读懂昌平的绿色蝶变")}
BEAT = 60 / 120
def S(path, t, z=1.0, cx=0.5, cy=0.5):
    return (path, t, z, z, cx, cy)
FX = lambda *a: {"flash": True, "fx": list(a)}
Q = json.load(open(W + "asr/q/final.json"))
def q(key, subs_per_seg, gap=0.12):
    src, segs = Q[key]
    return [(src, a, b, subs_per_seg[i], gap if i == 0 else 0.05) for i, (a, b) in enumerate(segs)]
def vo(n, subs, gap=0.12):
    import wave
    with wave.open(VO + f"V{n}.wav") as f: d = f.getnframes() / f.getframerate()
    return [(VO + f"V{n}.wav", 0.0, round(d, 3), subs, gap)]
NK = "中共南口特支教育基地"
LAST = (2.0, "push", S(D_("13"), 0.8))   # 横幅合影前：老师们举证书的情绪镜头

BLOCKS = [
 dict(pre=0.1, post=0.25, speech=q("Q1", [["今天呢，我做出来了一个"], ["田垄耕读这样一个研学路线的"], ["交互网页", "并且可以进行数据的收集"]], 0),
      shots=[(1.5, "push", S(H_("09"), 3.0, 1.0), FX()), (2.0, "face", ("qiu", 1.55, 0.5, 0.30), True),
             (1.5, "panel", ("qroute", 1.0, H_("09"), 8.0), FX()), (None, "panel", ("qcover", 2.0, H_("17"), 2.0), FX())]),
 dict(pre=0.1, post=0.15, loc=True, title=True, speech=vo(1, ["十二月十日", "北京昌平，一场雪后", "六十多位中小学思政课教师", "踏雪而来"], 0)
      + vo(2, ["北京昌平区教育委员会基教一科主办", "昌平区教师进修学校承办的", "思政课教师AI教学应用培训", "在这里开课"], 0.12),
      shots=[(2.0, "push", S(D_("10"), 0.2)), (2.0, "push", S(D_("11"), 5.5)), (2.0, "push", S(D_("12"), 6.2)), (2.4, "push", S(D_("01"), 0.3)),
             (4.6, "push", S(D_("02"), 6.0), "title"), (None, "push", S(L_("03"), 1.0, 1.1, 0.5, 0.42))]),
 dict(pre=0.05, post=0.25, speech=vo(3, ["跟着讲师边听边做", "做出作品", "还能领取学习证书"], 0)
      + q("C3", [["大家以为这些都是", "课件动起来，是吗？"], ["视频也可以动起来，是吧？"]], 0.2)
      + q("C4", [["还有智能体可以动起来", "这都是AI时代我们要用到的", "AI生成的各种多模态的资源"]], 0.15),
      shots=[(1.6, "push", S(H_("07"), 2.0)), (1.4, "push", S(H_("06"), 17.0)), (1.5, "push", S(H_("20"), 2.0)),
             (4.0, "face", ("cl3", 1.0, 0.5, 0.5), True), (None, "face", ("cl4", 1.0, 0.5, 0.5))]),
 dict(pre=0.05, post=0.2, speech=q("L1", [["让我最记忆深刻的就是", "我们可以通过AI", "来收集学情的一个问卷"]], 0)
      + q("L2", [["平常我们可能要用两三个小时", "甚至是一周的时间"]], 0.15)
      + q("L3", [["我们可以更快速、更便捷"], ["同时也更高效地", "能够看到学生的一个作答情况"]], 0.15),
      shots=[(3.2, "face", ("li", 1.5, 0.5, 0.30), True), (2.2, "push", S(L_("06"), 6.0)), (2.0, "push", S(H_("04"), 14.0)),
             (2.8, "face", ("li",), True), (2.0, "push", S(L_("07"), 9.0, 1.15, 0.5, 0.4)),
             (None, "push", S(H_("19"), 3.0))]),
 dict(pre=0.05, post=0.25, speech=vo(4, [NK, "明十三陵、居庸关、白浮泉", "老师们把昌平家门口的", "红色资源和历史文化", "一处处做进了思政课"], 0),
      shots=[(1.9, "panel", ("wnk", 0.2, D_("04"), 0.2)), (0.8, "panel", ("wsl", 0.2, D_("04"), 0.2)), (0.6, "panel", ("wls", 0.2, D_("04"), 0.2)),
             (0.8, "panel", ("wbf", 0.2, D_("04"), 0.2)), (1.4, "panel", ("wlx", 0.2, D_("06"), 0.2)), (None, "push", S(D_("06"), 2.0))]),
 dict(pre=0.05, post=0.2, speech=q("Y1", [["今天呢，在课上", "我制作了一个关于南口特支的", "现场的沉浸式体验的", "这么一个课件"]], 0)
      + q("Y2", [["我觉得能更好地让学生", "去真真切切地感受历史"]], 0.15),
      shots=[(2.6, "face", ("yang", 1.45, 0.5, 0.28), True), (2.6, "panel", ("ycover", 0.3, H_("12"), 2.0), FX()),
             (2.6, "panel", ("ystart", 0.5, H_("12"), 4.0)), (None, "push", S(H_("12"), 2.0))]),
 dict(pre=0.1, post=1.8, speech=q("Q3", [["回到学校里"], ["我也会把今天学习到的经验呢", "传递给学校的老师"]], 0)
      + vo(5, ["思政课的道理", "讲在学生脚下的土地上", "才最有分量", "飞象老师AI工作坊", "和昌平的思政老师一起", "把家门口的资源", "做成学生愿意走进去的课堂"], 0.3),
      shots=[(1.8, "push", S(H_("17"), 1.0)), (2.4, "face", ("qiu", 1.2, 0.5, 0.4), True), (2.2, "push", S(D_("03"), 4.0)),
             (2.0, "push", S(D_("08"), 5.0)), LAST,
             (None, "src", (REC + "group_cam.mp4", 0.0))]),   # 最后一镜：scripts/groupcam.py 预先合成的合影运镜
]
END_DUR = 3.4
TARGET_RATE, SPD_MIN, SPD_MAX = 5.8, 1.06, 1.18
_c, _d = {}, {}
for blk in BLOCKS:
    for src, a, b, subs, *_ in blk["speech"]:
        if src in IV: _c[src] = _c.get(src, 0) + len("".join(subs)); _d[src] = _d.get(src, 0) + (b - a)
SPEED = {k: round(min(SPD_MAX, max(SPD_MIN, TARGET_RATE / (_c[k] / _d[k]))), 3) for k in _c}
SPEED["cl3"] = SPEED["cl4"] = 1.12
PH = float(open(W + 'music/end.txt').read()) % BEAT
CUES, SPEECH, V, TAGS, FLASH, SAMPLES, EXTRA_OVER = [], [], [], [], [], [], []
LOCATION = None; t = 0.0
for blk in BLOCKS:
    t0 = t; tt = t0 + blk["pre"]; placed = []
    for j, (src, a, b, subs, gap) in enumerate(blk["speech"]):
        if j: tt += gap
        if src in IV: sp = SPEED[src]; path = IV[src]
        else: sp = VSPD; path = src
        SPEECH.append((round(tt, 3), path, a, b, subs, sp)); placed.append((tt, src, a, sp, (b - a) / sp)); tt += (b - a) / sp
    t1 = tt + blk["post"]; CUES.append(round(t0, 3))
    s = t0
    for d, kind, prm, *rest in blk["shots"]:
        opt = next((x for x in rest if isinstance(x, dict)), {}); tag = [x for x in rest if not isinstance(x, dict)]
        e = t1 if d is None else (PH + round((s + d - PH) / BEAT) * BEAT); d = e - s
        if kind == "face":
            k, zz = (prm[0], prm[1:]) if isinstance(prm, tuple) else (prm, ())
            segs = sorted([p for p in placed if p[1] == k], key=lambda p: p[0])
            cuts = [s] + [p[0] for p in segs if s + 0.35 < p[0] < e - 0.35] + [e]
            for j, (u0, u1) in enumerate(zip(cuts, cuts[1:])):
                # 口型：按本小段里占时最长的那句原声对齐（按起点所在句算，起点落在句尾时会把被剪掉的停顿画面带进来）
                ov = lambda p: min(u1, p[0] + p[4]) - max(u0, p[0])
                pt, _, pa, psp, _ = max(segs, key=ov)
                src_in = max(0, pa + (u0 - pt) * psp)
                z2 = tuple(zz) if (j % 2 == 0 or not zz) else (round(zz[0] * 1.1, 3),) + tuple(zz[1:])
                if not zz and j % 2: z2 = (1.1, 0.5, 0.45)
                V.append((round(u0, 3), round(u1, 3), "face", (IV[k], round(src_in, 3), psp) + z2))
            if tag and tag[0] is True: TAGS.append((k, round(s + 0.15, 3), round(e - 0.05, 3)))
        else:
            V.append((round(s, 3), round(e, 3), kind, prm))
            if tag and tag[0] == "title": EXTRA_OVER.append((W + "pack/title_card.png", round(s + 0.25, 3), round(min(e, s + 4.8), 3)))
            elif tag and isinstance(tag[0], str): TAGS.append((tag[0], round(s + 0.15, 3), round(e - 0.05, 3)))
        if opt.get("flash"): FLASH.append(round(s, 3))
        s = e
    if blk.get("loc"): LOCATION = ("北京 · 昌平", "2026.12.10", round(t0 + 0.15, 3), round(t0 + 2.3, 3))
    t = t1
END = round(t, 3)
V.append((END, round(END + END_DUR, 3), "end", None))
TOTAL = END + END_DUR
if __name__ == "__main__":
    print("TOTAL", round(TOTAL, 2), "END", END, SPEED, "blocks", CUES)
    for i, x in enumerate(V): print(f"{i:02d} {x[0]:6.2f}-{x[1]:6.2f} {x[2]:6s} {str(x[3])[-75:]}")
