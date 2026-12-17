"""检测「横屏素材被硬拉成竖屏」：每秒取一帧，算 垂直方向高频能量占比 ÷ 水平方向高频能量占比。
拉伸后的画面横向被放大，水平方向的高频变少，比值异常偏低。
用法：python3 stretch_check.py <视频> [...更多视频]
判读：整条都在 0.1–0.45 → 被拉伸（用引擎 wide 类型还原 16:9）；正常素材在 0.5 以上（运动模糊时偶尔掉一两秒）。
不要用梯度比值：0.75–0.9 区间分不清，天津滨海 A02 就这样漏掉过。"""
import sys, subprocess, numpy as np

def frames(path, w=270, h=480):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps=1,scale={w}:{h},format=gray",
                        "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, h, w).astype(np.float32)

def ratio(f):
    F = np.abs(np.fft.fftshift(np.fft.fft2(f - f.mean()))) ** 2
    h, w = F.shape; fy = np.abs(np.arange(h) - h // 2) / (h / 2); fx = np.abs(np.arange(w) - w // 2) / (w / 2)
    tot = F.sum() + 1e-9
    v = F[fy > 0.62, :].sum() / tot      # 垂直方向高频（行方向变化）
    hz = F[:, fx > 0.62].sum() / tot     # 水平方向高频
    return v / (hz + 1e-12)

for path in sys.argv[1:]:
    r = np.array([ratio(f) for f in frames(path)])
    verdict = "疑似横屏拉伸" if np.median(r) < 0.47 else "正常"
    print(f"{verdict}  中位 {np.median(r):.2f}  范围 {r.min():.2f}–{r.max():.2f}  {path}")
