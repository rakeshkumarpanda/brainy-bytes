#!/usr/bin/env bash
# The packages that the Java, JavaScript, TypeScript, Go and Rust programs of System Design use, for langrun.py.
# Needs a JDK 21 or newer, Maven, Node.js 22.18 or newer, Go, Rust with cargo, and cmake for rdkafka.
#   bash tools/sd-build/langs/_env/setup.sh [folder]        default folder /tmp/sdl (langrun.py reads $SD_LANGS)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; D="${1:-/tmp/sdl}"
mkdir -p "$D"/{java,node,go,rust/src}
cp "$HERE/pom.xml" "$D/java/"; (cd "$D/java" && mvn -q dependency:copy-dependencies -DoutputDirectory=lib)
cp "$HERE/package.json" "$D/node/"; (cd "$D/node" && npm install --legacy-peer-deps --no-audit --no-fund)
cp "$HERE/go.mod" "$HERE/go.sum" "$D/go/"; (cd "$D/go" && go mod download)
cp "$HERE/Cargo.toml" "$D/rust/"; [ -f "$D/rust/src/main.rs" ] || echo 'fn main() {}' > "$D/rust/src/main.rs"
(cd "$D/rust" && cargo build)
