#!/bin/sh
# One time set up for the k6 chapter builder. Everything lands in tools/k6-build/box/, which Git ignores.
# Needs Node.js 22+ and Go 1.24+ (Go downloads its own newer toolchain for k6 if it has to).
# Chromium for the browser chapter is taken from K6_BROWSER_EXECUTABLE_PATH or /opt/pw-browsers/chromium.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
BOX="$HERE/box"
K6=2.4.0
mkdir -p "$BOX/bin"

# k6 itself, built from the official Go module (the same source as the release binaries)
GOBIN="$BOX/bin" go install "go.k6.io/k6/v2@v$K6"
"$BOX/bin/k6" version

# the practice app's WebSocket and gRPC packages
cd "$BOX" && [ -f package.json ] || npm init -y >/dev/null
npm i -s ws@8.23.1 @grpc/grpc-js@1.14.7 @grpc/proto-loader
