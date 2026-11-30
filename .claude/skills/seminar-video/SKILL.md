---
name: seminar-video
description: Zoomなどで録音した対談・セミナーの音声から、見本スタイル（オフホワイト＋黒＋赤、要点カード＋図解＋字幕）の動画、文字起こし、概要（タイトル・説明・チャプター）、スライド資料、1枚図解を毎回同じ品質で作る。音声ファイルを渡されて「編集して」「動画にして」「文字起こし」「概要」「スライド」「図解」と頼まれたら必ず使う。
---

# セミナー動画キット

音声 → **動画・文字起こし・概要・スライド資料・1枚図解** を作る手順。
見た目と文章の決まりは `reference/` にある。**作る前に必ず読む**：
- `reference/style.md` … 見た目（動画・図解・スライド共通）
- `reference/writing.md` … 要点カード・概要・チャプター・字幕の文章ルール
- `reference/checklist.md` … 納品前チェック（全部通るまで納品しない）
- スライドを作るとき `reference/slides.md`、1枚図解を作るとき `reference/zukai.md`

## 0. 最初に聞くこと（足りないものだけ、1回でまとめて聞く）

1. 音声ファイル（Google Drive の共有リンク可）
2. 話者の表記（例：KT／HK）と、どちらが主に話すか
3. 伏せたい名前（字幕・文字起こしから置き換える）
4. 固有名詞・用語の正しい表記（例：ゆびとま、UG、イケハヤさん）
5. 番組名（右上に出す。例：「KT × HK ｜ AI実践トーク」）
6. 作るもの：動画／文字起こし／概要／スライド／1枚図解 のどれか（指定がなければ全部）
7. 告知（日時・場所）があれば

## 1. 準備

```bash
bash scripts/setup.sh          # 何度実行してもよい。モデル・フォント・ツールをそろえる
```
作業フォルダは `work/<日付_タイトル>/`（git には入れない）。音声は `work/<名前>/input/` に置く。
Google Drive のリンクは `https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t` を curl で取得。
ネットワークで止められたら、ブロックされたホストを環境の許可リストに追加する提案をする
（必要: drive.google.com, drive.usercontent.google.com, huggingface.co, cdn-lfs.hf.co, cas-bridge.xethub.hf.co, us.aws.cdn.hf.co, cas-server.xethub.hf.co, fonts.googleapis.com, fonts.gstatic.com）。

## 2. 文字起こし・話者分け（30分の音声で約10分）

```bash
python3 scripts/transcribe.py work/X/input/<音声> work/X      # バックグラウンドで実行
python3 scripts/diarize.py work/X/audio16k.wav work/X/transcript.json work/X/diar.json
```
- 話者は声のグループ 0/1 に分かれる。**名前を呼んでいる箇所**（「○○さん」）で、どちらが誰かを決める
  （相手の名前を呼ぶ側はもう一人）。確信が持てなければ利用者に聞く。
- 話者が1人なら diarize は飛ばしてよい。

## 3. 編集方針を作る → 利用者の確認をもらう（ここで必ず止まる）

`transcript_raw.txt` を最初から最後まで読み、`examples/project.example.json` の形で `work/X/project.json` を書く。
時刻はすべて**元の音声の秒数**。
- `keep`：残す区間。冒頭の接続確認・雑談、終わりの挨拶・録画停止、画面操作の待ち時間を外す。無音は自動で詰まる。
- `replace`：誤認識の修正。`hide_names`：伏せる名前。
- `chapters`：話題の切れ目ごと。15〜20個／30分が目安。
- `cards`：要点カード。**10〜20秒に1枚**（30分で100〜150枚）。書き方は `reference/writing.md`。
  図にできる話（手順・比較・入れ子・箇条）は `steps`/`list`/`nest` にする。
- `title`・`description`。

確認用に、次を**表にして**利用者に見せる：カット案（元の時刻と内容）、タイトル案3つ、概要、チャプター、
要点カード一覧（時刻・種類・文言、赤字部分は【】で示す）、推測で直した言葉。
「おまかせ」と言われていたら確認を飛ばしてよい。

## 4. 組み立て・確認・書き出し

```bash
python3 scripts/build_edit.py work/X
NODE_PATH=$(npm root -g) node scripts/render.js stills work/X <秒> <秒> ...   # 各カードの種類から最低1枚ずつ、長い文言のカード全部
```
静止画を**自分の目で見て**、はみ出し・重なり・改行位置を直す（直したら build_edit からやり直し）。
問題なければ本番（30分で約20分。バックグラウンドで実行）：
```bash
NODE_PATH=$(npm root -g) node scripts/render.js video work/X 4
```
できた `out/video.mp4` から数か所のコマを抜き出して確認し、`reference/checklist.md` を全部通す。

## 5. 納品

`work/X/out/` から、利用者が開ける場所（作業ディレクトリ直下の `deliverables/<名前>/`）にまとめて送る：
`動画.mp4`、`captions_ja.vtt`（Bunny Stream の字幕用）、`chapters.vtt`（Bunny Stream のチャプター用）、
`文字起こし.txt`、`概要.md`。スライド・図解は各リファレンスの手順で。
最後に、推測で直した箇所・確認していない部分・音声に残る名前などを正直に伝える。

## うまくいかない時（過去に起きたこと）

- faster-whisper がファイルを読めない（PyAV の `metadata_errors` エラー）→ transcribe.py は wav にしてから渡すので起きない。自分で書き換えない。
- Hugging Face のダウンロードが 403 → `HF_HUB_DISABLE_XET=1` を付け、上のホストを許可する。
- PyTorch は入れられない（ダウンロード元がブロック）→ 話者分けは sherpa-onnx を使う（diarize.py）。
- 字幕が1行に収まらない → build_edit.py が助詞の後ろに区切りを入れる。それでも長い字幕は `replace` で空白を入れる。
- 話者分けで片方のグループが 0 件になる（`[0 797]` のように出る）→ 以前の分け方が外れ値1つを別グループにしていた。diarize.py は長めの発言だけで2つに分けてから全発言を割り当てる方式に直した。
- 文字起こしで30秒ほどまとめて抜ける（1つの区間が異常に長く、文字が少ない）→ その区間だけ切り出して文字起こしし直し、transcript.json に差し込んでから diarize をやり直す。
