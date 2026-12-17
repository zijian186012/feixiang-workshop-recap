"""合影关键帧运镜（逐帧 PIL 合成，位置精确）。
用法：python3 groupcam.py <4K合影png> <输出mp4> <时长> '<json 关键帧 [[t, 前景宽, cx, cy], ...]>'
前景 = 合影按前景宽缩放；(cx, cy) 是要放到画面中心的点（合影比例坐标），超出边界时贴边；背景 = 同图虚化铺满。缓入缓出。"""
import sys, json, subprocess, numpy as np
from PIL import Image, ImageFilter
src, out, dur, K = sys.argv[1], sys.argv[2], float(sys.argv[3]), json.loads(sys.argv[4])
FPS, FW, FH = 30, 1080, 1920
im = Image.open(src).convert("RGB"); SW, SH = im.size
bg = im.resize((int(SW * FH / SH), FH), Image.LANCZOS); bx = (bg.width - FW) // 2
bg = bg.crop((bx, 0, bx + FW, FH)).filter(ImageFilter.GaussianBlur(40))
bg = Image.eval(bg, lambda v: int(v * 0.9))
def at(t):
    if t <= K[0][0]: return K[0][1:]
    for (t0, *a), (t1, *b) in zip(K, K[1:]):
        if t < t1:
            u = (t - t0) / (t1 - t0); s = u * u * (3 - 2 * u)
            return [x + (y - x) * s for x, y in zip(a, b)]
    return K[-1][1:]
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{FW}x{FH}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
n = int(round(dur * FPS))
for i in range(n):
    w, cx, cy = at(i / FPS); h = w * SH / SW
    x = FW / 2 - cx * w; y = FH / 2 - cy * h
    x = min(0, max(FW - w, x)) if w >= FW else (FW - w) / 2
    y = min(0, max(FH - h, y)) if h >= FH else (FH - h) / 2
    # 画面可见窗口 → 源图坐标
    vx0, vy0 = max(0, -x), max(0, -y); vx1, vy1 = min(w, FW - x), min(h, FH - y)
    k = SW / w; box = (vx0 * k, vy0 * k, vx1 * k, vy1 * k)
    tw, th = int(round(vx1 - vx0)), int(round(vy1 - vy0))
    fg = im.resize((tw, th), Image.LANCZOS, box=box)
    fr = bg.copy(); fr.paste(fg, (int(round(x + vx0)), int(round(y + vy0))))
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait(); print("ok", out, n)
