#!/usr/bin/env bash
set -euo pipefail

# One-command runner for Movie Creator (Lemo-Opuscar)
# Usage:
#   bash run.sh
#   SETUP_ONLY=1 bash run.sh   (install deps only, used by devcontainer postCreateCommand)
#   curl -fsSL https://raw.githubusercontent.com/1003115406-hub/movie-creator/main/run.sh | bash

REPO_URL="https://github.com/1003115406-hub/movie-creator.git"
LEMO_REPO="${LEMO_OPUSCAR_REPO:-https://github.com/lemomo-ai/lemo-opuscar.git}"
LEMO_REF="${LEMO_OPUSCAR_REF:-main}"
LIB="${LEMO_OPUSCAR_HOME:-$HOME/lemo-opuscar}"

if [ ! -f "./build.sh" ] || [ ! -f "./film/index.html" ]; then
  TARGET_DIR="${MOVIE_CREATOR_DIR:-$HOME/movie-creator}"
  if [ -d "$TARGET_DIR/.git" ]; then
    echo "-> Updating $TARGET_DIR..."
    git -C "$TARGET_DIR" pull --ff-only
  else
    echo "-> Cloning movie-creator into $TARGET_DIR..."
    git clone --depth 1 "$REPO_URL" "$TARGET_DIR"
  fi
  cd "$TARGET_DIR"
fi

ROOT_DIR="$(pwd -P)"

echo "-> Checking system prerequisites..."
for cmd in git node python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing required tool: $cmd"
    exit 1
  fi
done

NODE_MAJOR=$(node -p 'process.versions.node.split(".")[0]')
if [ "$NODE_MAJOR" -lt 20 ]; then
  echo "Node 20+ is required (found $(node -v))"
  exit 1
fi

if [ ! -f "$LIB/AGENTS.md" ] || [ ! -d "$LIB/core/render" ]; then
  echo "-> Cloning Lemo-Opuscar library into $LIB..."
  git clone --quiet --depth 1 --filter=blob:none --sparse --branch "$LEMO_REF" "$LEMO_REPO" "$LIB"
  (
    cd "$LIB"
    MSYS_NO_PATHCONV=1 git sparse-checkout set --no-cone \
      '/*' '!/styles/*/demo/' '!/styleboard/' '!/docs/readme/' '!/docs/cover.jpg' '!/styles/*/poster.jpg' \
      2>/dev/null || git sparse-checkout disable || true
    git config lemo.managed true
  )
else
  echo "-> Using Lemo-Opuscar library at $LIB"
fi

LIB="$(cd "$LIB" && pwd -P)"
export LEMO_OPUSCAR_HOME="$LIB"
mkdir -p "$LIB/.bin"
export PATH="$LIB/.bin:$PATH"

# Auto-install npm if node exists without npm
if ! command -v npm >/dev/null 2>&1; then
  echo "-> npm not found; bootstrapping npm into $LIB/.npm..."
  mkdir -p "$LIB/.npm"
  curl -fsSL https://registry.npmjs.org/npm/-/npm-10.9.2.tgz | tar -xz -C "$LIB/.npm"
  printf '#!/bin/sh\nexec node "%s/.npm/package/bin/npm-cli.js" "$@"\n' "$LIB" > "$LIB/.bin/npm"
  chmod +x "$LIB/.bin/npm"
fi

# Auto-install ffmpeg if missing
if ! command -v ffmpeg >/dev/null 2>&1; then
  OS=$(uname -s)
  ARCH=$(uname -m)
  if [ "$OS" = "Linux" ] && command -v apt-get >/dev/null 2>&1; then
    echo "-> Installing ffmpeg via apt-get..."
    if [ "$(id -u)" -eq 0 ]; then
      (apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg) || true
    elif command -v sudo >/dev/null 2>&1; then
      (sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg) || true
    fi
  fi

  if ! command -v ffmpeg >/dev/null 2>&1 && [ "$OS" = "Linux" ] && { [ "$ARCH" = "x86_64" ] || [ "$ARCH" = "aarch64" ]; }; then
    echo "-> Downloading static ffmpeg into $LIB/.bin..."
    FF_URL="https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz"
    [ "$ARCH" = "aarch64" ] && FF_URL="https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linuxarm64-gpl.tar.xz"
    TMP_FF=$(mktemp -d)
    curl -fsSL -L -o "$TMP_FF/ffmpeg.tar.xz" "$FF_URL"
    tar -xJf "$TMP_FF/ffmpeg.tar.xz" -C "$TMP_FF"
    FF_BIN_DIR=$(find "$TMP_FF" -type f -name ffmpeg -exec dirname {} \; | head -n 1)
    cp "$FF_BIN_DIR/ffmpeg" "$FF_BIN_DIR/ffprobe" "$LIB/.bin/"
    chmod +x "$LIB/.bin/ffmpeg" "$LIB/.bin/ffprobe"
    rm -rf "$TMP_FF"
  elif ! command -v ffmpeg >/dev/null 2>&1 && [ "$OS" = "Darwin" ] && command -v brew >/dev/null 2>&1; then
    echo "-> Installing ffmpeg via Homebrew..."
    brew install ffmpeg
  fi

  command -v ffmpeg >/dev/null 2>&1 || { echo "Missing required tool: ffmpeg"; exit 1; }
fi

sig() { cat "$@" 2>/dev/null | cksum | cut -d' ' -f1; }

(
  cd "$LIB"
  NODE_SIG=$(sig package.json package-lock.json)
  if [ "$(cat node_modules/.lemo-ok 2>/dev/null || true)" != "$NODE_SIG" ]; then
    echo "-> Installing Node dependencies..."
    npm install --no-audit --no-fund --loglevel=error
    echo "$NODE_SIG" > node_modules/.lemo-ok
  fi

  echo "-> Ensuring Playwright headless Chromium..."
  if ! node node_modules/playwright-core/cli.js install chromium-headless-shell >/dev/null 2>&1; then
    echo "! chromium-headless-shell unavailable; checking system Chrome or installing full chromium..."
    SYS_CHROME=""
    for bin in google-chrome chromium chromium-browser; do
      if command -v "$bin" >/dev/null 2>&1; then
        SYS_CHROME="$(command -v "$bin")"
        break
      fi
    done
    if [ -n "$SYS_CHROME" ]; then
      echo "-> Using system Chrome: $SYS_CHROME"
      echo "$SYS_CHROME" > "$LIB/.playwright-chrome"
    else
      node node_modules/playwright-core/cli.js install chromium
      FOUND_CHROME=$(find "$HOME/.cache/ms-playwright" -name "chrome" -type f 2>/dev/null | head -n 1 || true)
      [ -n "$FOUND_CHROME" ] && echo "$FOUND_CHROME" > "$LIB/.playwright-chrome"
    fi
  fi

  # On Linux, ensure Chromium shared libraries (libnspr4, libatk-1.0, etc.) are installed
  if [ "$(uname -s)" = "Linux" ]; then
    if ! (ldconfig -p 2>/dev/null | grep -q libnspr4 && ldconfig -p 2>/dev/null | grep -q libatk-1.0); then
      echo "-> Installing Playwright Chromium system libraries..."
      if [ "$(id -u)" -eq 0 ]; then
        node node_modules/playwright-core/cli.js install-deps chromium >/dev/null 2>&1 || true
      elif command -v sudo >/dev/null 2>&1; then
        sudo node node_modules/playwright-core/cli.js install-deps chromium >/dev/null 2>&1 || true
      fi
    fi
  fi

  if [ ! -x .venv/bin/python ] && [ ! -f .venv/Scripts/python.exe ]; then
    echo "-> Creating Python virtual environment..."
    if command -v uv >/dev/null 2>&1; then
      uv venv --quiet --python 3.12 .venv
    else
      PY_BIN=""
      for c in python3.12 python3.13 python3.11 python3; do
        if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
          PY_BIN="$c"
          break
        fi
      done
      [ -n "$PY_BIN" ] || { echo "Python 3.11+ is required"; exit 1; }
      "$PY_BIN" -m venv .venv
    fi
  fi

  if [ -f .venv/Scripts/python.exe ] && [ ! -e .venv/bin/python ]; then
    mkdir -p .venv/bin
    printf '#!/bin/sh\nPYTHONUTF8=1 PYTHONIOENCODING=utf-8 exec "$(dirname "$0")/../Scripts/python.exe" "$@"\n' > .venv/bin/python
    chmod +x .venv/bin/python
  fi

  PY_SIG=$(sig requirements.txt)
  if [ "$(cat .venv/.lemo-core 2>/dev/null || true)" != "$PY_SIG" ]; then
    echo "-> Installing Python core packages..."
    if command -v uv >/dev/null 2>&1; then
      UPY=.venv/bin/python
      [ -f .venv/Scripts/python.exe ] && UPY=.venv/Scripts/python.exe
      uv pip install --quiet --python "$UPY" -r requirements.txt
    else
      .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt
    fi
    echo "$PY_SIG" > .venv/.lemo-core
  fi
)

if [ "${SETUP_ONLY:-0}" = "1" ]; then
  echo "Setup complete (SETUP_ONLY=1). Run 'bash build.sh' whenever you want to render."
  exit 0
fi

echo "-> Building the movie..."
bash "$ROOT_DIR/build.sh"

FILM_PATH="$ROOT_DIR/film/out/film.mp4"
echo ""
echo "Movie ready: $FILM_PATH"

if command -v open >/dev/null 2>&1; then
  open "$FILM_PATH"
elif command -v xdg-open >/dev/null 2>&1 && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  xdg-open "$FILM_PATH" >/dev/null 2>&1 &
elif command -v cmd.exe >/dev/null 2>&1; then
  WIN_PATH=$(cygpath -w "$FILM_PATH" 2>/dev/null || echo "$FILM_PATH")
  cmd.exe /c start "" "$WIN_PATH" >/dev/null 2>&1 || true
else
  echo "Headless environment detected. Open or download the video from:"
  echo "  $FILM_PATH"
fi
