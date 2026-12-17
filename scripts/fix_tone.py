"""修正 TTS 单字声调（Praat 音高重合成，不改音色）。依赖：pip install --user praat-parselmouth
用法：
  查看：python3 fix_tone.py show <in.wav> <起> <止>              打印该区间 F0/强度，找准这个字的韵母段
  修改：python3 fix_tone.py set  <in.wav> <out.wav> <韵母起> <韵母止> <声调1-4> [拉长倍数=1.0]
声调轮廓按说话人音域自动取（区间前 1.5 秒的 F0 第10/90百分位）：
  1 高平  2 中升高  3 中降低再微扬（低而长）  4 高降低
例：儋州片「工作坊」的「坊」TTS 读成二声，用户要求三声：set V1_orig.wav V1.wav 6.24 6.47 3 1.25"""
import sys, numpy as np, parselmouth
from parselmouth.praat import call
mode = sys.argv[1]; snd = parselmouth.Sound(sys.argv[2])
p = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=500)
if mode == "show":
    a, b = float(sys.argv[3]), float(sys.argv[4]); it = snd.to_intensity(time_step=0.01)
    for t in np.arange(a, b, 0.02): print(f"{t:.2f} f0={p.get_value_at_time(t) or 0:6.1f} int={it.get_value(t) or 0:5.1f}")
    sys.exit()
out, a, b, tone = sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]); stretch = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
f = np.array([p.get_value_at_time(t) or np.nan for t in np.arange(max(0, a - 1.5), a, 0.01)]); f = f[~np.isnan(f)]
lo, hi = np.percentile(f, 10), np.percentile(f, 90); mid = (lo + hi) / 2
shape = {1: [hi, hi, hi, hi], 2: [mid, mid * 0.97, (mid + hi) / 2, hi], 3: [mid * 0.95, lo, lo * 0.97, lo * 1.12], 4: [hi * 1.02, (hi + mid) / 2, mid, lo]}[tone]
man = call(snd, "To Manipulation", 0.01, 75, 500); pt = call(man, "Extract pitch tier")
call(pt, "Remove points between", a - 0.005, b + 0.02)
for k, v in enumerate(shape): call(pt, "Add point", a + (b - a) * k / 3, float(v))
call([pt, man], "Replace pitch tier")
if stretch != 1.0:
    dt = call(man, "Extract duration tier")
    for t, v in [(a - 0.02, 1.0), (a, stretch), (b, stretch), (b + 0.02, 1.0)]: call(dt, "Add point", t, v)
    call([dt, man], "Replace duration tier")
res = call(man, "Get resynthesis (overlap-add)"); res.save(out, "WAV")
print(f"音域 {lo:.0f}–{hi:.0f}Hz，目标轮廓 {[round(v) for v in shape]}，新时长 {res.duration:.2f}s（时间线里该句出点要同步更新）")
