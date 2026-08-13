#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "This launcher is intended for macOS."
  exit 1
fi

if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew is required but is not installed."
  echo "Install it from https://brew.sh and run this command again."
  exit 1
fi

required_formulas=(python@3.13 python-tk@3.13 openjdk)
missing_formulas=()

for formula in "${required_formulas[@]}"; do
  if ! brew list --versions "$formula" >/dev/null 2>&1; then
    missing_formulas+=("$formula")
  fi
done

if (( ${#missing_formulas[@]} )); then
  echo "Installing required macOS packages: ${missing_formulas[*]}"
  brew install "${missing_formulas[@]}"
fi

python_bin="$(brew --prefix python@3.13)/bin/python3.13"
java_home="$(brew --prefix openjdk)/libexec/openjdk.jdk/Contents/Home"

export JAVA_HOME="$java_home"
export PATH="$JAVA_HOME/bin:$PATH"

if [[ ! -x .venv/bin/python ]]; then
  echo "Creating the Python environment..."
  "$python_bin" -m venv .venv
fi

echo "Installing or updating Coherent Transcribe..."
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet --editable .

echo "Opening Coherent Transcribe..."
exec .venv/bin/transcribe
