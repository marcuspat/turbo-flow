#!/usr/bin/env bash
# Exercise the packaged bin link and the wrapper in a temporary project.
set -euo pipefail
scratch=$(mktemp -d)
trap 'python3 -I -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$scratch"' EXIT
export HOME="$scratch/home" GATE_LOG="$scratch/history" GIT_CONFIG_NOSYSTEM=1
mkdir -p "$HOME" "$scratch/project"
archive=$(npm pack --silent --ignore-scripts --pack-destination "$scratch")
npm install --offline --no-audit --no-fund --ignore-scripts --prefix "$scratch" "$scratch/$archive"
bin="$scratch/node_modules/.bin/turbo-flow"
cd "$scratch/project"
git init -q
"$bin" demo --auto
"$bin" init
wrapper="$HOME/.local/bin/tf"
"$wrapper" doctor
"$wrapper" wrapped --share
"$wrapper" completion bash | grep -q 'handoff'
"$wrapper" completion zsh | grep -q 'wrapped'
python3 -I "$scratch/node_modules/turbo-flow/rig-lite/test_flow.py"
