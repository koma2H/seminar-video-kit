# 1枚図解の作り方

動画と同じテンプレートで、1枚の PNG（1920×1080）を書き出す。見た目は `style.md` と同じ。

1. 図にする内容を決める：話の中の「手順」「比較」「包含関係」「箇条」のうち一番伝えたいもの1つ。
2. 型を選ぶ（`style.md` の表）：手順→`steps`、比較→`steps`（`arrows:false`）、包含→`nest`、箇条→`list`、一言→`message`/`big`。
3. `examples/zukai.example.json` の形で JSON を書く：
   - `eyebrow`（左上の赤い小見出し。例「図解」）、`title`（左上の見出し）、`series`（右上）
   - `card`：図の中身。`title` に図のタイトル、`note` に結論の一文（赤は1か所）
4. 書き出し：
   ```bash
   NODE_PATH=$(npm root -g) node scripts/render.js zukai work/X/zukai.json work/X/out/図解.png
   ```
5. PNG を見て、はみ出し・重なりがないか確認してから渡す。

正方形や縦長が必要と言われたら、テンプレートの `html,body` の幅・高さと `#card` の位置を調整した複製を作る（元のテンプレートは変えない）。
