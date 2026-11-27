#!/usr/bin/env bash
# 作業環境の準備（何度実行しても安全）。リポジトリ直下で実行: bash scripts/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# 1) Python パッケージ（文字起こし・話者分け）
python3 -c "import faster_whisper, sherpa_onnx, sklearn" 2>/dev/null || \
  pip install -q faster-whisper sherpa-onnx scikit-learn soundfile

# 2) モデルの事前ダウンロード（Hugging Face。HF_HUB_DISABLE_XET で CDN 経由にする）
export HF_HUB_DISABLE_XET=1
python3 - <<'EOF'
from huggingface_hub import snapshot_download, hf_hub_download
snapshot_download('mobiuslabsgmbh/faster-whisper-large-v3-turbo')
hf_hub_download('csukuangfj/speaker-embedding-models', '3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx')
print('models ok')
EOF

# 3) 日本語フォント（Noto Sans JP 400/700/900）を templates/fonts に置く
mkdir -p templates/fonts
for w in 400 700 900; do
  f=templates/fonts/NotoSansJP-$w.ttf
  [ -s "$f" ] && continue
  url=$(curl -sS -A "Mozilla/4.0" "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@$w" | grep -o 'https://[^)]*' | head -1)
  curl -sS -o "$f" "$url"
done
ls templates/fonts

# 4) ブラウザ（Playwright + Chromium はクラウド環境に入っている前提）
node -e "require('playwright')" 2>/dev/null || NODE_PATH=$(npm root -g) node -e "require('playwright')" && echo "playwright ok"
command -v ffmpeg >/dev/null && echo "ffmpeg ok"
