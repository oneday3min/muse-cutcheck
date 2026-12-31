# muse-cutcheck

[English](README.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [한국어](README.ko.md)

**See both sides of every cut before you export.**

Edit vertical videos locally with Python and FFmpeg. Open one HTML report to compare the last frame of each shot with the first frame of the next. Click a timestamp to replay the transition.

![Watch the comparison](docs/compare.gif)

[Watch the comparison · MP4](docs/compare.mp4) · At 2 seconds the left preview cuts to black. On the right, changing the second shot’s `start` from 0 to 12 skips half a second at 24 fps. The black-frame warning clears. The editor still makes the final call.

| Edit | Review | Export |
| --- | --- | --- |
| Trim clips by frame, add stills, replace speech and time subtitles. | Find black frames, freezes, silence and audio peaks in a 540p preview. | Render 1080 × 1920 from the sources. Changed inputs stop the export. |

No extra Python packages, model downloads or cloud accounts. Your footage stays local.

[MIT](LICENSE) · v0.1.0

The automated test edits two shots, verifies both cut frames and subtitles, exports a 1080 × 1920 MP4 and audits it again. FFmpeg and optional Pillow are separate dependencies with their own licenses.

## Reproduce the cut

Only this optional demo needs Pillow. Use Python with Pillow 10+ already installed in its environment and FFmpeg on PATH. The script generates two clips locally with quiet test noise. The comparison above is muted.

~~~sh
python3 -I -B demo.py demo-run
~~~

`demo-run/before/review.html` → `demo-run/after/review.html`

Open both reports in your browser. Compare the cut at 2 seconds and the review lists in each audit.json. For another run use a new directory.

## Quick start

Use Python 3.10+ with a recent FFmpeg and ffprobe on PATH. The FFmpeg build needs libx264, AAC and the filters reported by check. Install a suitable font and use a build with libass for burned captions.

~~~sh
python3 -I -B cutcheck.py check
python3 -I -B test_cutcheck.py
~~~

The smoke test creates temporary test frames and non-musical noise. It tests a two-shot cut, review images, input drift and cue overlap. No assets are downloaded.

## Edit a local copy

Copy [example.json](example.json) beside your own local clip.mp4, still.png and voice.wav. The example assumes a 24 fps clip at least three seconds long with audio, and a voice clip no longer than three seconds. Use trusted media only. Start and caption positions count from zero. End frames are exclusive. Each caption is [start, end, text] relative to its shot. Multiple cues per shot are allowed.

~~~sh
python3 -I -B cutcheck.py preview example.json proof01
# Watch proof01/master.mp4 and inspect proof01/review.html and master.srt.
python3 -I -B cutcheck.py final example.json export01 --reviewed proof01
python3 -I -B cutcheck.py audit export01/master.mp4 check01
~~~

Use fresh output paths. Preview is 540×960. Final is 1080×1920 from the sources. The project and input hashes must match. The reviewed flag records the operator's choice and is not a digital signature. A voice replaces all clip audio and starts at the cut. Short audio is padded. A still needs a voice track and receives a gentle push-in. Set burn to true and add a font family in font to burn the sidecar cues. Verify glyph coverage visually.

## Reading results

Exit code 2 indicates a hold or invalid input. REVIEW means the file still needs eyes and ears. Check black, frozen or silent intervals individually. Review safe areas, speakers, pronunciation, rights and captions before delivery. The program never publishes. Reports include hashes, audio levels, profile, pixel format and faststart checks.

Use a single integer source frame rate (24, 25, 30, 50 or 60), constant-rate media, up to 150 shots and ten minutes. Fractional or variable frame rates, mixed frame rates, audio stems and beat matching are outside this version. Intermediate files are retained in the output folder. Treat review reports as private because they contain source names and fingerprints.

## Contributing

Add a synthetic regression test with each bug fix. Include Python and FFmpeg versions in issue reports. Do not attach private inputs, credentials, full local paths or unredacted logs. Run the tests from a fresh checkout before proposing changes.
