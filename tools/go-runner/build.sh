#!/usr/bin/env bash
# Build the Go runner of the Code Playground and the Go chapters: assets/playground/gorun.wasm.
# It is the yaegi Go interpreter (github.com/traefik/yaegi v0.16.3) with a small patch (yaegi-record.patch) that
# reports every statement without pausing, which is how line by line traces are recorded, and a second one
# (yaegi-args.patch) that fixes the arguments of defer and go when the statement runs, as the Go specification says.
#   bash tools/go-runner/build.sh          builds the wasm file and copies Go's wasm_exec.js next to it
#   bash tools/go-runner/build.sh cli      also builds ./gorun-cli for quick checks on this computer
#   bash tools/go-runner/build.sh cli-only builds ./gorun-cli only and leaves assets/playground untouched
#                                          (tools/go-build/gokit.py uses this, so a chapter build never rewrites gorun.wasm)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$HERE"
rm -rf vendor
go mod vendor
patch -s -p1 -d vendor/github.com/traefik/yaegi < yaegi-record.patch
patch -s -p1 -d vendor/github.com/traefik/yaegi < yaegi-args.patch
python3 fixgen.py vendor/github.com/traefik/yaegi
if [ "${1:-}" = cli-only ]; then
  go build -mod=vendor -o gorun-cli .
  rm -rf vendor
  exit 0
fi
GOOS=js GOARCH=wasm go build -mod=vendor -ldflags="-s -w" -trimpath -o "$ROOT/assets/playground/gorun.wasm" .
cp "$(go env GOROOT)/lib/wasm/wasm_exec.js" "$ROOT/assets/playground/go-wasm-exec.js"
if [ "${1:-}" = cli ]; then go build -mod=vendor -o gorun-cli .; fi
rm -rf vendor
ls -la "$ROOT/assets/playground/gorun.wasm"
