# 各环节的工具与做法

这份文档只讲「怎么操作」和「哪里有坑」；做什么、为什么，见 `craft.md`。

## 1. 读素材、认人

- **素材形态**：用户通常给一个粗剪文件夹，按镜头类别拼好，比如采访、讲师、屏幕、学员、全景、手部、氛围、品牌物料、大场面。另外附素材表、转写、交接说明，有时还有活动通知。全部读完再动手。
- **交接说明的结论要核对**，它出过错。比如儋州那份把天津参考片写成「3 人 25 秒」。
- **拼图看画面**：
  - 用 `scripts/contact_sheet.py <视频> <输出.jpg> [间隔秒] [每行]`，它只解关键帧，很快。
  - 每条素材都要看拼图，不要只看说明。证书镜头被标成「全景」，横屏拉伸也看不出来，都是这样漏掉的。
  - 选中的时间点要单独抽一帧确认，因为关键帧的时间会有偏差。
- **认人**：靠衣服、发型、手表、电脑壳、桌牌、大屏上的名字，把每位受访者和他的现场镜头、作品对上。列成表。
- **活动通知**：活动全称、主办和承办、日期、对象和人数、嘉宾，都以通知为准。
- **横屏拉伸检测**：`python3 scripts/stretch_check.py <视频...>`。中位数低于约 0.47 就是被拉伸了（实测：拉伸后约 0.24，正常 1.0 以上）。
- **稳定度**：逐帧做相位相关，算全局位移，挑晃动分最低的窗口，再抽帧确认内容。不开防抖。
- **隐私**：
  - 素材表、投稿明细里常有手机号。只在本机用，不写进飞书文档，也不发给任何外部服务。
  - 带屏幕的镜头，首尾各抽一帧放大检查。

## 2. 转写与原声切点

- **整段转写**：
  ```
  whisper <audio> --model large-v3-turbo --language zh --word_timestamps True --condition_on_previous_text False --initial_prompt "飞象老师，AI工作坊，<人名>…"
  ```
  这个模型很慢，不要和大批量抽帧同时跑。
- **常见识别错误**：「飞象」会被认成飞向、飞翔、非常；「工作坊」会被认成工作房；「特支」会被认成特制、特别。人名和机构名一律以用户给的为准。
- **定切点**：
  - whisper 给的词时间常常偏早 0.1–0.2 秒，只能当参考。
  - 用 20ms 帧算能量曲线（dB）：入点落在第一个字起音前约 0.12 秒；出点落在最后一个字能量跌到底（约 -30dB 以下）之后的静音里，但不能吃到下一个字。
  - 「试」「卷」「况」这类字尾音拖得长，要特别留意。
- **核对**：`python3 scripts/verify_quotes.py <源.wav> <quotes.txt>`，把每句单独切出来再转写一遍，看头尾。
- **保存切点**：核对过的切点存成 `asr/q/final.json`，格式是 `{key: [源, [[入,出], ...]]}`。时间线直接读这个文件，以后改动也不会丢。

## 3. 飞书文档（脚本与信息核对）

- **工具**：`lark-cli`，用用户身份。
  - 先读 `lark-cli skills read lark-doc references/lark-doc-create.md`，按 XML 格式写。
  - `--content @file` 只接受当前目录下的相对路径。
- **文档结构**：
  1. 人名条与案例信息表（配定妆照）；
  2. 活动基本信息；
  3. 待确认问题（用 checkbox）；
  4. 旁白稿（编号 V1…）；
  5. 分段脚本表（段落 / 时长 / 声音含源时间码 / 画面 / 包装）；
  6. 关键画面拼图；
  7. 配乐说明。
- **插图**：用 `docs +media-insert --selection-with-ellipsis "<段落原文>"` 插到对应段落后面。改动大的时候，整篇 overwrite 再重新插图。用 Python 的 `str.replace` 前，先 assert 只匹配到一处。
- **授权过期**：请用户在终端里运行 `! lark-cli auth login`。
- **不写进文档**：手机号等个人信息。

## 4. 旁白 TTS

- **切句**：用户自己做 TTS，通常是几句连在一起的一个文件。用 silencedetect 找句间停顿，切成 V1…，再用 whisper 核对每句内容。
- **读音**：提醒用户「工作坊」的「坊」读三声，「AI」读 A-I，数字读成汉字。
- **修声调**：某个字声调读错了，用 `scripts/fix_tone.py`（Praat 音高重合成，不改音色）。
  - 先用 `show` 找到这个字的韵母段，再用 `set` 套目标声调；三声建议拉长 1.25 倍。
  - 改完原文件留一份 `_orig` 备份；时长变了要同步更新时间线。
  - 我们自己听不了音频，修完请用户确认。

## 5. 作品录屏

### 页面准备
- **飞象分享页**（`feixianglaoshi.com/#/chat?share=1&communityContentId=…`）：作品在 iframe 的 srcdoc 里。
  - 用 ego-browser 取出 HTML 存到本地，再打开 `file://` 录。
  - 需要「开始答题」这类运行时的作品，导出后跑不起来，要在线录。
  - 不点「提交」，免得往老师的真实看板里写数据。
- **直接可打开的 app 链接**（`/app/xxx/`）：直接录。
- **视口**：ego 打开 file:// 页面时带约 67% 的缩放。用 `setDeviceMetricsOverride({width:840,height:600,deviceScaleFactor:1.875})`，CSS 视口就回到 1260×900，截图是 1575×1125。先打印 `innerWidth` 确认，个别页面不受缩放影响。

### 录制方式
- **普通页面**：CDP 循环调用 `Page.captureScreenshot`，记下时间戳，再用 ffmpeg concat 按实际时长合成 30fps。不用 startScreencast，它的 ack 在 ego 里不工作。
- **canvas 或 JS 驱动的重动画**：实时截图只有每秒约 5 帧，要用虚拟时钟录。
  - 用 `Page.addScriptToEvaluateOnNewDocument` 接管 `performance.now` 和 `requestAnimationFrame`；
  - 每帧推进 33.333ms 再截图，鼠标动作按帧号排表；
  - 这样出来是严格 30 帧、不卡。
- **纯 CSS 动画**：可以用 `Animation.setPlaybackRate 0.2` 放慢 5 倍录，合成时把每帧时长乘以 0.2。
  - 但它不会放慢 JS 定时器，JS 驱动的部分恢复原速后会快 5 倍，看起来像闪屏。这种页面改用虚拟时钟。
- **长页面滚动**（数据看板这类）：用 `captureBeyondViewport` 截整页长图，再用 PIL 逐帧裁切，合成平滑滚动（smoothstep，亚像素插值）。只滚到统计区，避开「学生明细」。

### 交互
- **拖拽**：用真实的 CDP 鼠标事件 `Input.dispatchMouseEvent`（mousePressed / Moved / Released，buttons:1），坐标就是 CSS 坐标。脚本合成的 PointerEvent 遇到 `setPointerCapture` 会失效。截图里看不到真光标，要在页面里注入一个假指针，作品在 iframe 里的就注入到 contentWindow。
- **点按钮**：先把按钮滚进可视区，再取坐标；页面自己滚动后，旧坐标会失效。
- **游戏类**：
  - 要「每下都踩准」：在游戏脚本 IIFE 的末尾注入一个 setInterval，到点就调用游戏自己的 tap 处理函数。从外部 evaluate 访问不到 IIFE 里的变量。
  - 首页和游玩画面分开录：首页只停留、鼠标在卡片间移动；讲首页动效时不能出现倒计时。
- **题目随机的工具**：录到哪道就用哪道，不要说是某道特定的题。

### 收尾
- 录完关掉 task space（`finish({keep:[]})`）。
- 作品标题从 HTML 的 `<title>` 或 `<h1>` 里抄。

## 6. 合成

- **时间线**：从下面两种写法里选一种起步，复制到项目里改。
  - `scripts/timeline_blocks.py`（昌平，**推荐**）：按段落写，镜头自动对拍，倍速自动算，露脸口型自动对齐。
  - `scripts/timeline_example.py`（儋州）：手排绝对时间。MUSIC_MAP、SFX 的格式在这里看。
- **运行**：`python3 scripts/build_recap.py <时间线.py>`。
  - 完整重建约 4–5 分钟。只改了声音时加 `--audio-only`，但总时长变了必须完整重建。
  - 只重渲某几个镜头：`ONLY=1,13,14 python3 scripts/build_recap.py <时间线.py>`，输出到 `build/tmp/vNN.mp4`，再按 §7 拼回成片。
- **镜头类型**：
  - `src`：固定画面，可以带放大倍数和中心点；
  - `face`：露脸，和原声同倍速；
  - `push`：起止倍数写成一样，就是固定构图，不要真推；
  - `panel`：作品面板；
  - `wide`：还原横屏；
  - `end`：落版。
  - 合影先用 `groupcam.py` 合成成片段，再当作 `src` 放进时间线。
- **其他可选项**：
  - `FLASH`：白闪入，只给开场作品亮相用；
  - `SAMPLES`：外部音效。用 sound skill 从 Freesound 下 CC0 的音效，先量出有声段，裁成单发；增益 -9 到 -13dB；
  - `EXTRA_OVER`：叠字卡等 PNG；
  - `SPEECH_GAIN`：逐句补响度。
- **露脸口型的算法**（timeline_blocks.py 已经实现）：
  ```python
  # placed: [(在成片的开始, 源key, 源入点, 倍速, 在成片的时长), ...]，(u0,u1) 是露脸镜头在拼接点切开后的一小段
  ov = lambda p: min(u1, p[0] + p[4]) - max(u0, p[0])
  pt, _, pa, psp, _ = max(segs, key=ov)       # 选和本小段重叠最长的那句
  src_in = max(0, pa + (u0 - pt) * psp)       # 画面入点
  ```
  出片后用声音包络的互相关量偏差，应在 ±20ms 以内。
- **配乐压低**：按人声区间做音量包络。间隔小于 1.6 秒的合并；入声前 0.35 秒缓降约 -11dB，出声后 0.9 秒缓升，用余弦曲线。不用 sidechaincompress。
- **出片后自检**：
  - 每个镜头中点抽一帧拼图；
  - `ffmpeg -af ebur128=peak=true` 量响度；
  - 结尾每 0.5 秒看一次音量；
  - 成片整段重新转写。

## 7. 局部重渲后拼回成片（保住色彩）

- **背景**：素材和成片都是 HLG（`bt2020nc / arib-std-b67 / bt2020`，tv range）。
- **会出问题的做法**：
  - 一旦经过 rgb24（PIL 读写、`-pix_fmt rgb24` 的管道），就会做一次色彩矩阵转换。
  - 如果输出又没写色彩标记，播放器会按 SDR 显示，整条片子发灰发白（昌平 v4 的问题）。
- **正确做法**：
  - 逐帧替换时，用 yuv420p 原始数据：`-fps_mode passthrough -f rawvideo -pix_fmt yuv420p`。
  - 按帧号 round(t×30) 换帧。
  - 输入和输出都写上 `-color_range tv -colorspace bt2020nc -color_trc arib-std-b67 -color_primaries bt2020`。
- **不要用 trim/concat 拼**：成片时间戳不规整，帧数会对不上。
- **交付前**：用 ffprobe 核对色彩标记和原版一致；再拿替换段前后的 Y 均值对比原版。

## 8. 交付与留底

- **目录**：
  ```
  项目/交付/视频/xxx_vN.mp4
  项目/交付/文字与制作记录/   ← 时间线.py、asr/q/final.json、旁白原文件、
                              每版的 人声.wav / 配乐.wav / 音效.wav 三条分轨、作品录屏、配乐原文件
  ```
  `_work/` 是临时工作区，用户清理电脑时可能被删掉（昌平 12-13 就整个被删过）。重做一版需要的东西，都要放进 `交付/`。
- **版本**：每版递增保存，旧版不删。
- **分轨丢了、只想换一段旁白时**：
  1. 用 demucs（`~/.venvs/demucs/bin/python -m demucs --two-stems=vocals -n htdemucs`）把成片那一段分出「去人声底」；
  2. 新配音去掉首尾空白，长停顿压到约 0.18 秒，尽量按原倍速放进原来的时长，这样画面、字幕、卡点都不用动；
  3. 音量按分离出的旧人声 RMS 对齐；
  4. 接缝落在前后两句人声之间的空隙里，两端各做 60ms 交叉淡化；
  5. 最后转写窗口核对：去人声底的转写里应该只有音乐幻觉，没有人话。

## 9. 配乐（Suno）

1. **写 demo**：`scripts/compose_theme.py <输出目录>` 写主旋律，改 SECT 让段落小节数对齐剪辑，120–128 BPM。
2. **在 Suno 生成**：ego-browser 打开 suno.com/create（用户已登录）→ Advanced → Audio → Upload，描述选 Song Demo → 模式选 Cover → 歌词填 [Instrumental]。
   - Exclude 填 `vocals, choir, heavy drums, EDM drop, dubstep`；Audio Influence 65%，Weirdness 35%。
   - Styles 写两种风格各生成一次。第二次要重新从 Audio → Browse → Remix 选回 demo。
   - 风格方向（每期按气氛改写，不要照抄）：
     - 旋律主导，持续的弦乐或钢琴长音铺底，加连续的八分低音和四拍底鼓，逐段递增，进高潮前加滚奏；
     - 避免拨弦琶音那种点状音，也不要频繁的过门和镲。
     - 参考句：`instrumental, hopeful cinematic documentary pop, sustained strings and piano melody, steady eighth-note bass, four-on-the-floor soft kick, building energy, 124 bpm, keep the original melody and song structure, no vocals`
3. **人机验证**：遇到 Cloudflare 真人验证，交给用户处理（`task.handOff()`），不要绕过。
4. **下载**：每次下载都会消耗用户每月有限的次数（Pro 每月 8 次）。先让用户在 Suno 里试听、挑定一首，只下载那一首的 WAV。下载用 `page.waitForEvent("download")` 加 `saveAs`。
5. **测网格**：`scripts/music_grid.py <wav> 100 140` 测 BPM 和小节线，按每小节的能量找出前奏、满编、回落、高潮、收尾。把结尾小节的时间记到 `music/end.txt`，timeline_blocks.py 会用它来对拍。
6. **按整小节拼接**：
   - 作品第一次亮相时进满编；
   - 采访密集的段落用回落段；
   - 收尾旁白配高潮；
   - 最后接原曲自带的结尾小节加余音。
   - 时长变了，就用整小节来增减。
