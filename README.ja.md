# muse-cutcheck

[English](README.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [한국어](README.ko.md)

**書き出す前に、すべてのカットのつなぎ目をチェック。**

縦動画を手元のPCで編集できます。生成された `review.html` を開くと、前のカットの最終フレームと次のカットの先頭フレームが横に並びます。時刻をクリックすると、切り替わる少し前から再生できます。

![比較動画を見る](docs/compare.gif)

[比較動画を見る · MP4](docs/compare.mp4) · 2秒のところで左の映像が黒くなります。右は2カット目の `start` を0から12に変更し、冒頭の0.5秒を飛ばした映像です。24fpsで黒画面の警告が消えたことを確認できます。最終判断は編集者が行います。

| 編集 | 確認 | 書き出し |
| --- | --- | --- |
| フレーム単位のトリミング、静止画の挿入、音声の差し替え、字幕の設定 | 540pで黒画面、映像の停止、無音、音声ピークを確認 | 元の素材から1080 × 1920で出力。確認後に素材や編集内容が変わると停止 |

[MIT](LICENSE) · v0.1.0

自動テストでは2カットを編集し、つなぎ目の前後のフレームと字幕を確認します。1080 × 1920のMP4を書き出し、再検査します。FFmpegとオプションのPillowにはそれぞれのライセンスが適用されます。

## 手元で再現する

このデモに限り、Pillow 10以上を導入したPython環境が必要です。FFmpegにパスを通してください。小さなテストノイズを含む動画を2本、ローカルで生成します。上の比較動画は無音です。

~~~sh
python3 -I -B demo.py demo-run
~~~

`demo-run/before/review.html` → `demo-run/after/review.html`

両方のレポートをブラウザで開き、2秒のつなぎ目と各 audit.json の review 欄を比較します。再実行には別のフォルダー名を使ってください。

## 素材なしで試す

Python 3.10以上、FFmpeg、ffprobeを使います。追加のPythonパッケージやクラウドアカウントは不要です。テストでは一時的なテスト映像とノイズを生成します。

~~~sh
python3 -I -B cutcheck.py check
python3 -I -B test_cutcheck.py
~~~

## 最初の6秒を作る

[編集例](example.json)と同じフォルダーに、音声付きの24fps動画 `clip.mp4`（3秒以上）、静止画 `still.png`、ナレーション `voice.wav`（3秒以内）を置きます。各カットは72フレームです。字幕の開始はカットの先頭を0とし、終了フレームは含みません。

~~~sh
python3 -I -B cutcheck.py preview example.json proof01
python3 -I -B cutcheck.py final example.json export01 --reviewed proof01
python3 -I -B cutcheck.py audit export01/master.mp4 check01
~~~

プレビューを作ったら `proof01/review.html` を開き、音声と字幕ファイルも確認してから final に進んでください。字幕を映像に焼き込む場合は libass が必要です。`burn` を true にして `font` にインストール済みの日本語フォント名を指定します。

終了コード2は要確認です。REVIEW の場合も発音や字幕の読みやすさは自分で確かめてください。出力先は毎回新しいフォルダーを指定してください。自動投稿は行いません。
