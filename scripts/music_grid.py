"""分析配乐的节拍网格与段落能量，用于按小节拼接配乐。
用法：python3 music_grid.py <music.wav> [BPM下限=100] [BPM上限=140]
（自相关容易把 120 认成 80/160，所以按生成时给 Suno 的 BPM 设一个窄范围）
输出：BPM、拍长、推荐的小节起点、每小节能量（dB）。看能量跳变找"前奏/满编/回落/高潮/收尾"。"""
import sys, subprocess, numpy as np
from scipy.signal import butter, sosfilt
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', '22050', '-f', 's16le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(float) / 32768; sr = 22050
lo = sosfilt(butter(4, 150, 'low', fs=sr, output='sos'), x); hop = 256
e = np.array([np.sum(lo[i * hop:(i + 1) * hop] ** 2) for i in range(len(lo) // hop)])
od = np.maximum(0, np.diff(np.log(e + 1e-8), prepend=0)); tmax = len(x) / sr
best = None
bl = float(sys.argv[2]) if len(sys.argv) > 2 else 100; bh = float(sys.argv[3]) if len(sys.argv) > 3 else 140
for P in np.arange(60 / bh, 60 / bl, 0.0005):
    for ph in np.arange(0, P, 0.005):
        idx = (np.arange(ph, tmax, P) * sr / hop).astype(int); idx = idx[idx < len(od)]
        s = od[idx].mean()
        if best is None or s > best[0]: best = (s, P, ph)
_, P, ph = best
def bar_db(a): seg = x[int(max(a, 0) * sr):int((a + 4 * P) * sr)]; return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
k = max(range(4), key=lambda k: np.abs(np.diff([bar_db(a) for a in np.arange(ph + k * P, tmax - 2, 4 * P)])).max())
b0 = ph + k * P
print(f"BPM≈{60 / P:.2f}  拍长 {P:.4f}s  小节 {4 * P:.3f}s  小节线 = {b0:.2f} + n×{4 * P:.3f}")
a = b0 - 4 * P * int(b0 / (4 * P)); i = 0
while a < tmax:
    print(f"bar{i:2d} {a:6.2f}s {bar_db(a):6.1f}dB", end=" | " if i % 4 != 3 else "\n"); a += 4 * P; i += 1
print()
