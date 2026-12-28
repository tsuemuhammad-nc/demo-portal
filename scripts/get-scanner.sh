#!/usr/bin/env bash
# Downloads one pinned scanner into .tools/ and checks it against the checksum below. Prints where it is.
#   ./scripts/get-scanner.sh gitleaks|trivy
# To update a version, change it here with the new checksums from that project's release page.
set -euo pipefail
cd "$(dirname "$0")/.."
GITLEAKS=8.30.1 TRIVY=0.77.0
case "$1-$(uname -s)-$(uname -m)" in
  gitleaks-Linux-x86_64)  FILE=linux_x64      SUM=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb ;;
  gitleaks-Linux-aarch64) FILE=linux_arm64    SUM=e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080 ;;
  gitleaks-Darwin-arm64)  FILE=darwin_arm64   SUM=b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5 ;;
  gitleaks-Darwin-x86_64) FILE=darwin_x64     SUM=dfe101a4db2255fc85120ac7f3d25e4342c3c20cf749f2c20a18081af1952709 ;;
  trivy-Linux-x86_64)     FILE=Linux-64bit    SUM=c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6 ;;
  trivy-Linux-aarch64)    FILE=Linux-ARM64    SUM=fd74c0251b136a68532f1cdbe38c3a52c2da1b4f11b0b81f643babfbc36ca595 ;;
  trivy-Darwin-arm64)     FILE=macOS-ARM64    SUM=83a0ed9b360e31c07b9bdfed3dadea01136f83fbe3b7f6f57112b2aa033783c5 ;;
  trivy-Darwin-x86_64)    FILE=macOS-64bit    SUM=80418b41b3371b2013a28d438f6051e0d430ba6619a71efb4bcb423b367fdfd7 ;;
  *) echo "No $1 download is set up for this computer. On Windows, use WSL." >&2; exit 2 ;;
esac
case "$1" in
  gitleaks) VERSION=$GITLEAKS URL="https://github.com/gitleaks/gitleaks/releases/download/v$GITLEAKS/gitleaks_${GITLEAKS}_$FILE.tar.gz" ;;
  trivy)    VERSION=$TRIVY    URL="https://github.com/aquasecurity/trivy/releases/download/v$TRIVY/trivy_${TRIVY}_$FILE.tar.gz" ;;
esac
DIR=".tools/$1-$VERSION"
if [ ! -x "$DIR/$1" ]; then
  mkdir -p "$DIR"
  curl -fsSL --retry 3 "$URL" -o "$DIR/download.tar.gz"
  echo "$SUM  $DIR/download.tar.gz" | shasum -a 256 -c - >&2 || { rm -f "$DIR/download.tar.gz"; exit 2; }
  tar -xzf "$DIR/download.tar.gz" -C "$DIR" "$1"
  rm "$DIR/download.tar.gz"
fi
echo "$PWD/$DIR/$1"
