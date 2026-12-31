# muse-cutcheck

[English](README.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [한국어](README.ko.md)

**导出前，把每个剪辑点的前后两帧并排看清楚。**

在本地剪辑竖屏视频。打开 `review.html`，就能对照上一个镜头的最后一帧和下一个镜头的第一帧。点击时间戳，从切换前的片段开始回放。

![观看前后对比视频](docs/compare.gif)

[观看前后对比视频 · MP4](docs/compare.mp4) · 第 2 秒时，左侧画面变黑。右侧将第二个镜头的 `start` 从 0 改为 12，在 24 帧/秒下跳过开头的半秒。黑屏警告随之消失，最终仍由剪辑师确认。

| 剪辑 | 检查 | 导出 |
| --- | --- | --- |
| 按帧裁剪、插入图片、替换配音、设置字幕时间 | 在 540p 预览中定位黑屏、画面冻结、静音和音频峰值 | 用原始素材导出 1080 × 1920 视频。素材或剪辑方案有变动时停止导出 |

[MIT](LICENSE) · v0.1.0

自动测试会剪辑两个镜头，检查切点前后的画面和字幕，导出 1080 × 1920 的 MP4 文件并再次检测。FFmpeg 和可选的 Pillow 分别遵循各自的许可证。

## 在本地复现

只有这个可选示例需要 Pillow。请使用已安装 Pillow 10 或更高版本的 Python 环境，并将 FFmpeg 加入 PATH。脚本会在本地生成两段带有低音量测试噪声的视频。上方的对比视频为静音。

~~~sh
python3 -I -B demo.py demo-run
~~~

`demo-run/before/review.html` → `demo-run/after/review.html`

用浏览器打开两份报告，对比第 2 秒的转场和各自 audit.json 中的 review 列表。再次运行时请换用新的目录名。

## 无需自备素材即可试用

需要 Python 3.10 或更高版本、FFmpeg 和 ffprobe。无需安装第三方 Python 包或注册云服务。测试会临时生成测试画面和噪声。

~~~sh
python3 -I -B cutcheck.py check
python3 -I -B test_cutcheck.py
~~~

## 制作第一条 6 秒短片

将[剪辑示例](example.json)和三个文件放在同一目录下。准备一段带声音的 24 fps 视频 `clip.mp4`（至少 3 秒）、一张图片 `still.png` 和一段配音 `voice.wav`（不超过 3 秒）。每个镜头占 72 帧。字幕时间从各镜头的第 0 帧开始计算，不包含结束帧。

~~~sh
python3 -I -B cutcheck.py preview example.json proof01
python3 -I -B cutcheck.py final example.json export01 --reviewed proof01
python3 -I -B cutcheck.py audit export01/master.mp4 check01
~~~

生成预览后，先打开 `proof01/review.html` 检查转场、声音和字幕文件，再执行 final。若要将字幕压入画面，请使用支持 libass 的 FFmpeg，将 `burn` 设为 true，并在 `font` 中填写本机已安装的中文字体名称。

退出码 2 表示需要排查。即使显示 REVIEW，仍需人工确认发音和字幕可读性。每次输出都要指定新目录。工具不会自动发布。
