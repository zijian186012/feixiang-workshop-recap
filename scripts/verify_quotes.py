"""把每句要用的原声单独切出来重新转写，确认首尾不多字、不漏字。
用法：python3 verify_quotes.py <源音频.wav> <quotes.txt> [whisper模型=small]
quotes.txt 每行：名称 入点 出点   （秒，指源音频内时间）
注意：转写里品牌名/人名常错（飞象→飞向/飞翔，坊→房），只看边界是否干净。"""
import sys, subprocess, os, tempfile
src, qf = sys.argv[1], sys.argv[2]; model = sys.argv[3] if len(sys.argv) > 3 else "small"
d = tempfile.mkdtemp(prefix="quotes_"); names = []
for line in open(qf, encoding="utf-8"):
    if not line.strip() or line.startswith("#"): continue
    n, a, b = line.split()[:3]; names.append(n)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", a, "-to", b, "-i", src, f"{d}/{n}.wav"])
subprocess.run(["whisper", *[f"{d}/{n}.wav" for n in names], "--model", model, "--language", "zh", "--output_format", "txt",
                "--output_dir", d, "--initial_prompt", "以下是普通话。飞象老师，AI工作坊。"], capture_output=True)
for n in names:
    t = open(f"{d}/{n}.txt", encoding="utf-8").read().replace("\n", " ") if os.path.exists(f"{d}/{n}.txt") else "(无)"
    print(f"{n:12s} {t}")
