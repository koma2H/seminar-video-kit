# スライド資料の作り方

## 作り方
- Claude の **Slides アーティファクト**で作る（PowerPoint・PDF に書き出せる）。
  Artifact ツールの `quickstart`（intent: slides）→ 指示どおりに `project/deck.json`・`project/deck.css`・スライドファイルを書く。
- `project/deck.css` は **`templates/slides/deck.css` をそのまま使う**（色・文字・部品がすべて入っている）。
- フォントは Noto Sans JP（`faces` に `{"noto-sans-jp":{"family":"Noto Sans JP","href":"https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;700;900&display=swap"}}`）。
- 部品の書き方は `templates/slides/examples/` を見本にする（表紙・章扉・流れ図・カード3枚・数字比較・告知）。

## 構成（30分の対談で15〜20枚）
1. 表紙（`class="mark"`＋`<div class="band">`、タイトルの強調語だけ赤）
2. 今日の流れ（カード3枚）
3. 章ごとに：章扉（`mark`＋`band`＋`ghost` の大きな薄い章番号）→ 内容ページ 3〜6枚
4. 告知（あれば）→ まとめ（カード3枚）

## ルール
- **黒背景は使わない**。背景は白 `section` と薄いグレー `section.alt` を交互に。
- 赤は強調語・強調カード（`.card.hl`）・`callout` の左線だけ。
- 1ページ1メッセージ。箇条書きよりカード・流れ図・大きな数字。
- 各ページの `<aside>` に、そのページで話した内容の要約（発表者ノート）を入れる。
- 左下に資料名、右下にページ番号（`<div class="foot">…<span class="pg"></span></div>`）。
- 作ったら全ページを描画して確認（はみ出し・重なり）。
