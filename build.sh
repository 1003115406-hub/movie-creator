#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
LIB="${LEMO_OPUSCAR_HOME:-$HOME/lemo-opuscar}"
WORKERS="${WORKERS:-1}"

# Load local .env if present (kept out of git)
if [ -f "$ROOT_DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$ROOT_DIR/.env"
  set +a
fi

# Pick film name from argument, or default to the most recently modified film under films/
FILM_NAME="${1:-}"
if [ -z "$FILM_NAME" ]; then
  if [ -d "$ROOT_DIR/films" ]; then
    FILM_NAME=$(ls -1t "$ROOT_DIR/films" 2>/dev/null | head -n 1 || true)
  fi
fi

if [ -z "$FILM_NAME" ] || [ ! -f "$ROOT_DIR/films/$FILM_NAME/index.html" ]; then
  echo "Usage: bash build.sh <film-name>"
  echo "Available films:"
  for d in "$ROOT_DIR"/films/*/; do
    [ -f "${d}index.html" ] && echo "  - $(basename "$d")"
  done
  exit 1
fi

PROJECT="$ROOT_DIR/films/$FILM_NAME"
echo "=== Building film: $FILM_NAME ==="

[ -d "$LIB/.bin" ] && export PATH="$LIB/.bin:$PATH"

if [ ! -d "$LIB/core/render" ] || [ ! -x "$LIB/.venv/bin/python" ] || [ ! -d "$LIB/node_modules" ]; then
  echo "-> Environment not initialized yet; running one-time setup..."
  SETUP_ONLY=1 bash "$ROOT_DIR/run.sh"
  [ -d "$LIB/.bin" ] && export PATH="$LIB/.bin:$PATH"
fi

# Ensure edge-tts is available even in previously initialized .venv
"$LIB/.venv/bin/python" -c "import edge_tts" 2>/dev/null || \
  "$LIB/.venv/bin/python" -m pip install --quiet --disable-pip-version-check edge-tts

# Auto-detect PLAYWRIGHT_CHROME if chromium-headless-shell is not present
if [ -z "${PLAYWRIGHT_CHROME:-}" ]; then
  if [ -f "$LIB/.playwright-chrome" ]; then
    export PLAYWRIGHT_CHROME="$(cat "$LIB/.playwright-chrome")"
  elif ! find "$HOME/.cache/ms-playwright" -name "chrome-headless-shell" -type f 2>/dev/null | grep -q .; then
    FOUND_CHROME=$(find "$HOME/.cache/ms-playwright" -name "chrome" -type f 2>/dev/null | head -n 1 || true)
    if [ -n "$FOUND_CHROME" ]; then
      export PLAYWRIGHT_CHROME="$FOUND_CHROME"
    else
      for bin in google-chrome chromium chromium-browser; do
        if command -v "$bin" >/dev/null 2>&1; then
          export PLAYWRIGHT_CHROME="$(command -v "$bin")"
          break
        fi
      done
    fi
  fi
fi

mkdir -p "$PROJECT/out"

echo "-> [1/4] Generating soundtrack, SFX and voiceover (out/mix.wav)..."
PYTHONPATH="$LIB" "$LIB/.venv/bin/python" "$PROJECT/mix.py" "$PROJECT/out/mix.wav"

echo "-> [2/4] Running text readability check (readcheck.mjs)..."
(cd "$LIB" && node core/render/readcheck.mjs "$PROJECT")

echo "-> [3/4] Rendering 1080p 24fps video (out/video.mp4)..."
(cd "$LIB" && node core/render/video.mjs "$PROJECT" --fps 24 --workers "$WORKERS" --out "$PROJECT/out/video.mp4")

echo "-> [4/4] Muxing video + audio into out/film.mp4..."
FF_MAJOR=$(ffmpeg -version 2>/dev/null | sed -n '1s/^ffmpeg version n\{0,1\}\([0-9][0-9]*\)\..*/\1/p' || echo "0")
if [ "${FF_MAJOR:-0}" -ge 7 ]; then
  (cd "$LIB" && sh core/render/mux.sh "$PROJECT/out/video.mp4" "$PROJECT/out/mix.wav" "$PROJECT/out/film.mp4" 24 2)
else
  echo "! ffmpeg < 7 detected (${FF_MAJOR}.x): using manual AAC mux fallback"
  ffmpeg -y -loglevel error -i "$PROJECT/out/video.mp4" -i "$PROJECT/out/mix.wav" \
    -c:v copy -c:a aac -b:a 192k -shortest "$PROJECT/out/film.mp4"
fi

cp -f "$PROJECT/out/film.mp4" "$PROJECT/out/${FILM_NAME}.mp4"
echo "Done: $PROJECT/out/film.mp4 (and $PROJECT/out/${FILM_NAME}.mp4)"
