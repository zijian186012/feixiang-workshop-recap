"""素材缩略图拼版（只解关键帧，3072 高 HEVC 也很快），每格左上角标时间，用于挑镜头。
用法：python3 contact_sheet.py <视频> <输出.jpg> [间隔秒=3] [每行=12]
注意：标注时间是关键帧时间，取用前用单帧抽图再确认一次。"""
import sys, subprocess, json, os, tempfile
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 3; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 12
d = tempfile.mkdtemp()
r = subprocess.run(["ffmpeg", "-v", "info", "-skip_frame", "nokey", "-i", src, "-vf",
                    f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{step})',scale=120:-1,showinfo", "-vsync", "vfr", f"{d}/%05d.jpg"],
                   capture_output=True, text=True)
ts = [float(l.split("pts_time:")[1].split()[0]) for l in r.stderr.splitlines() if "pts_time:" in l]
fs = sorted(os.listdir(d)); ims = [Image.open(f"{d}/{f}") for f in fs]
if not ims: sys.exit("无帧")
w, h = ims[0].size; rows = (len(ims) + cols - 1) // cols; c = Image.new("RGB", (w * cols, h * rows))
for i, (im, t) in enumerate(zip(ims, ts)):
    x, y = (i % cols) * w, (i // cols) * h; c.paste(im, (x, y)); dr = ImageDraw.Draw(c)
    dr.rectangle((x, y, x + 46, y + 14), fill=(0, 0, 0)); dr.text((x + 2, y + 1), f"{t:.0f}s", fill=(255, 255, 0))
c.save(out); print(out, len(ims), "帧")
