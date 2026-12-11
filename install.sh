#!/usr/bin/env bash
# Installs everything into ViralCutter/.venv (Python 3.12 via uv). Linux and macOS.
#   ./install.sh          auto-detects an NVIDIA GPU (nvidia-smi)
#   ./install.sh --cpu    force the CPU build (slow transcription)
set -euo pipefail
cd "$(dirname "$0")"

GPU=auto
[ "${1:-}" = "--cpu" ] && GPU=cpu
[ "${1:-}" = "--cuda" ] && GPU=cuda
if [ "$GPU" = auto ]; then
  if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then GPU=cuda; else GPU=cpu; fi
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "!! ffmpeg fehlt. Debian/Ubuntu: sudo apt install ffmpeg | Fedora: sudo dnf install ffmpeg | macOS: brew install ffmpeg" >&2
  exit 1
fi
if ! command -v uv >/dev/null 2>&1; then
  echo "== Installiere uv (schneller Python-Paketmanager) ..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

cd ViralCutter
echo "== Lege Python-Umgebung an (ViralCutter/.venv) ..."
uv venv --python 3.12 --allow-existing .venv
export VIRTUAL_ENV="$PWD/.venv"

if [ "$GPU" = cuda ]; then
  echo "== NVIDIA-GPU: PyTorch mit CUDA 12.4"
  uv pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu124
  uv pip install onnxruntime-gpu==1.20.1
  EXTRA="--extra-index-url https://download.pytorch.org/whl/cu124"
else
  echo "== Ohne NVIDIA-GPU: PyTorch fuer CPU (Transkription ist dann deutlich langsamer)"
  uv pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu
  uv pip install onnxruntime==1.20.1
  EXTRA="--extra-index-url https://download.pytorch.org/whl/cpu"
fi
uv pip install -r requirements.txt $EXTRA
[ -f api_config.json ] || cp api_config.example.json api_config.json

cd ..
chmod +x start.sh clip.sh
echo
echo "Fertig. Start: ./start.sh  (oeffnet http://127.0.0.1:7870)"
echo "Gemini-API-Key in der Clip-Zentrale unter Einstellungen eintragen (kostenlos: https://aistudio.google.com/apikey)."
