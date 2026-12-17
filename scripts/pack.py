"""飞象老师 AI 工作坊活动记录片 · 包装渲染（1080x1920 透明 PNG）

所有元素都输出整帧大小（1080x1920）的透明 PNG，合成时直接 overlay=0:0。
本机 ffmpeg 没有 drawtext/subtitles 滤镜，所以文字一律在这里用 PIL 渲染。

尺寸来源：天津参考片（576x1024）实测 ×1.875；人名条参数取自 人名条.psd「群組 1」。
"""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
ASSETS = Path(__file__).resolve().parent.parent / "assets"
BADGE = str(ASSETS / "badge_ai_workshop.png")      # 「飞象老师®｜AI工作坊」压屏条
WORDMARK = str(ASSETS / "logo_wordmark.png")        # 落版用：只有「飞象老师」四个字
GREEN = (36, 186, 110)
BADGE_H, BADGE_POS = 104, (84, 170)   # 左上压屏条：往里收，避免视频号适配裁边（承德审片意见）

# ---------- 字体 ----------
_FONT_DIRS = [Path.home() / "Library/Fonts", Path("/Library/Fonts")]
def F(weight, size):
    """MiSans：Normal/Regular/Medium/Demibold/Semibold/Bold/Heavy"""
    for d in _FONT_DIRS:
        p = d / f"MiSans-{weight}.ttf"
        if p.exists(): return ImageFont.truetype(str(p), size)
    raise FileNotFoundError(f"缺字体 MiSans-{weight}.ttf，请安装 MiSans")

def _pingfang():
    """人名条名字用苹方 SC Medium（PSD 原设）。macOS 把 PingFang 放在 AssetsV2 里，路径带哈希，需要搜。"""
    import glob
    for p in glob.glob("/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc") + ["/System/Library/Fonts/PingFang.ttc"]:
        if os.path.exists(p): return p
    return None
def PF_MEDIUM(size):
    p = _pingfang()
    if p:
        for i in range(24):
            try:
                f = ImageFont.truetype(p, size, index=i)
                if f.getname() == ("PingFang SC", "Medium"): return f
            except OSError: break
    return F("Medium", size)

# ---------- 字幕 ----------
def subtitle(text, out):
    """白字黑描边 + 轻投影，居中，64 号 MiSans Bold，中心 y=1682（参考片 897/1024）。每屏 ≤14 字。"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); f = F("Bold", 64)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.text((W / 2 + 2, 1682 + 3), text, font=f, anchor="mm", fill=(0, 0, 0, 140), stroke_width=5, stroke_fill=(0, 0, 0, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(im).text((W / 2, 1682), text, font=f, anchor="mm", fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=(20, 20, 20, 255))
    im.save(out)

# ---------- 人名条 ----------
def _slice3(img, w, l, r):
    h = img.height; mid = img.crop((l, 0, img.width - r, h)).resize((max(1, w - l - r), h))
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); o.alpha_composite(img.crop((0, 0, l, h)), (0, 0))
    o.alpha_composite(mid, (l, 0)); o.alpha_composite(img.crop((img.width - r, 0, img.width, h)), (w - r, 0)); return o

def _italic_text(text, font, fill, tracking=0):
    w = int(sum(font.getlength(c) for c in text) + tracking * (len(text) - 1)) + 40; h = int(font.size * 1.5)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 10
    for c in text: d.text((x, h / 2), c, font=font, fill=fill, anchor="lm"); x += font.getlength(c) + tracking
    k = 0.21  # 仿斜体，对应 PSD FauxItalic
    im = im.transform((w + int(h * k), h), Image.AFFINE, (1, k, -h * k, 0, 1, 0), resample=Image.BICUBIC)
    return im.crop(im.getbbox()) if im.getbbox() else im

def nametag(name, title, out, scale=0.85, pos=(36, 1450)):
    """纸飞机 + 白色名字条 + 绿色头衔条。名字：苹方中黑 83px 仿斜体 #00170F；头衔：MiSans Normal 36px 仿斜体。
    条长随文字自动拉伸（三段式拉伸，保住斜切头和圆角尾）。title 传 None 则只有名字条。"""
    nm = _italic_text(name, PF_MEDIUM(83), (0, 23, 15), tracking=4)
    tt = _italic_text(title, F("Normal", 36), (2, 42, 29), tracking=-1) if title else None
    wb = Image.open(ASSETS / "nt_whitebar.png"); gb = Image.open(ASSETS / "nt_greenbar.png"); pl = Image.open(ASSETS / "nt_plane.png")
    wbw = max(376, nm.width + 208)
    c = Image.new("RGBA", (2400, 143), (0, 0, 0, 0))
    if tt:
        gl = 68 + wbw - 155; gw = max(300, (68 + wbw - 12 - gl) + tt.width + 70)
        c.alpha_composite(_slice3(gb, gw, 70, 110), (gl, 54))
    c.alpha_composite(_slice3(wb, wbw, 80, 110), (68, 14)); c.alpha_composite(pl, (0, 0))
    c.alpha_composite(nm, (180, 14 + (111 - nm.height) // 2 - 2))
    if tt: c.alpha_composite(tt, (68 + wbw - 12, 54 + (71 - tt.height) // 2 + 2))
    c = c.crop(c.getbbox()); c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
    if pos[0] + c.width > W - 20: print(f"[警告] 人名条过长 {c.width}px，考虑缩短头衔：{title}")
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.alpha_composite(c, pos); im.save(out); return c.size

# ---------- 地点标签 ----------
def location(place, date, out, x=500, y=1300, k=1.65):
    """绿色定位针 + 地名(66) + 日期(50)，白字带柔影，位于开场全景右下偏中（承德审片意见：放大）。"""
    def draw(im, pin, hole, txt):
        d = ImageDraw.Draw(im); q = lambda *v: [(x + v[i] * k if i % 2 == 0 else y + v[i] * k) for i in range(len(v))]
        d.ellipse(q(0, 0, 34, 34), fill=pin); d.polygon(q(4, 24, 30, 24, 17, 50), fill=pin); d.ellipse(q(11, 11, 23, 23), fill=hole)
        d.text(q(50, -6), place, font=F("Semibold", int(40 * k)), fill=txt); d.text(q(52, 50), date, font=F("Medium", int(30 * k)), fill=txt)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw(sh, (0, 0, 0, 200), (0, 0, 0, 200), (0, 0, 0, 200))
    im = sh.filter(ImageFilter.GaussianBlur(9)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
    draw(im, GREEN, (255, 255, 255), (255, 255, 255, 255))
    im.save(out)

# ---------- 作品面板（现场为底 + 作品局部浮层） ----------
def panel_assets(pw, ph, caption, under_out, over_out, mask_out, px=40, py=None, badge=True):
    """作品面板的三层素材：under=阴影；mask=圆角遮罩(pw×ph)；over=白描边 + 左上压屏条 + 署名胶囊。
    面板中心默认 y≈880，下方留给署名胶囊，再下方是字幕区。返回面板左上角 (px, py)。"""
    if py is None: py = int(880 - ph / 2)
    r = 26
    m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=r, fill=255); m.save(mask_out)
    un = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(un).rounded_rectangle((px - 4, py + 10, px + pw + 4, py + ph + 22), radius=r + 6, fill=(0, 0, 0, 150))
    un.filter(ImageFilter.GaussianBlur(22)).save(under_out)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((px - 5, py - 5, px + pw + 5, py + ph + 5), radius=r + 5, outline=(255, 255, 255, 235), width=5)
    if badge:
        b = Image.open(BADGE).convert("RGBA"); b = b.crop(b.getbbox()); s = BADGE_H / b.height
        ov.alpha_composite(b.resize((int(b.width * s), BADGE_H), Image.LANCZOS), BADGE_POS)
    f = F("Medium", 34); tw = f.getlength(caption); cy = py + ph + 30
    d.rounded_rectangle((px, cy, px + tw + 48, cy + 58), radius=29, fill=(255, 255, 255, 235))
    d.ellipse((px + 20, cy + 23, px + 32, cy + 35), fill=GREEN)
    d.text((px + 40, cy + 29), caption, font=f, fill=(16, 38, 32), anchor="lm")
    ov.save(over_out); return px, py

# ---------- 信息字卡 ----------
def titlecard(lines, out, y=1180, small=None):
    """活动全称等信息字卡：白底圆角卡片 + 左侧绿条，深色字，居中偏下，带柔影。
    lines：主文字行（MiSans Bold 54，每行 ≤16 字）；small：可选的上方小字（如主办方，MiSans Medium 36）。
    「宁可干净清楚」：天津滨海试过纸飞机+斜切条+斜体三层，被评「更差了」，退回这一版。用 EXTRA_OVER 叠 4–5 秒。"""
    fb, fs = F("Bold", 54), F("Medium", 36)
    rows = ([(small, fs, (90, 110, 100))] if small else []) + [(t, fb, (16, 38, 32)) for t in lines]
    lh = [int(f.size * 1.45) for _, f, _ in rows]
    tw = max(f.getlength(t) for t, f, _ in rows)
    cw, ch = int(tw + 64 + 56), sum(lh) + 56
    cw = min(cw, W - 2 * 60); x0 = (W - cw) // 2; y0 = int(y - ch / 2)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 10, x0 + cw, y0 + ch + 10), radius=28, fill=(0, 0, 0, 110))
    im = sh.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=28, fill=(255, 255, 255, 240))
    d.rounded_rectangle((x0 + 26, y0 + 28, x0 + 36, y0 + ch - 28), radius=5, fill=GREEN)
    ty = y0 + 28
    for (t, f, c), h in zip(rows, lh):
        d.text((x0 + 64, ty + h / 2), t, font=f, fill=c, anchor="lm"); ty += h
    if tw + 120 > W - 120: print(f"[警告] 字卡过宽，拆行：{lines}")
    im.save(out)

# ---------- 落版 ----------
def endcard(out):
    """白底 + 右上绿/左下蓝柔光 + 中间「飞象老师」四字标准字（不带图标）。"""
    bg = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse((700, -300, 1500, 500), fill=(150, 230, 170, 160)); g.ellipse((-500, 1300, 300, 2200), fill=(160, 215, 245, 150))
    g.ellipse((-400, -400, 200, 200), fill=(190, 240, 200, 90))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    lg = Image.open(WORDMARK).convert("RGBA"); w = 440; lg = lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)
    bg.alpha_composite(lg, ((W - w) // 2, 860 - lg.height // 2)); bg.save(out)

if __name__ == "__main__":  # 自检：渲染一套样例到 /tmp/pack_preview
    o = "/tmp/pack_preview/"; os.makedirs(o, exist_ok=True)
    subtitle("它把抽象的知识变成了可视化", o + "sub.png"); nametag("A老师", "某某第一小学", o + "nt.png")
    location("海南 · 儋州", "2026.11", o + "loc.png"); endcard(o + "end.png")
    titlecard(["昌平区中小学思政课教师", "AI教学应用培训"], o + "title.png", small="北京市昌平区教育委员会主办")
    panel_assets(1000, 860, "某某老师作品 · 作品名", o + "pu.png", o + "po.png", o + "pm.png"); print("ok ->", o)
