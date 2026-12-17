#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$repo_dir/firmware"
docker run --rm \
  -v "$repo_dir:/repo" \
  -v cornix-zmk-workspace:/ws \
  -w /ws \
  zmkfirmware/zmk-build-arm:stable \
  bash -euo pipefail -c '
    rm -rf config && cp -r /repo/cornix config
    [[ -d .west ]] || west init -l config
    west update --narrow --fetch-opt=--depth=1
    west zephyr-export
    build() {
      local name=$1 board=$2; shift 2
      west build -p -s zmk/app -d "build/$name" -b "$board" "$@"
      cp "build/$name/zephyr/zmk.uf2" "/repo/firmware/$name.uf2"
    }
    build cornix-left cornix_left//zmk -S studio-rpc-usb-uart -- -DZMK_CONFIG=/ws/config
    build cornix-right cornix_right//zmk -- -DZMK_CONFIG=/ws/config
    build cornix-settings-reset cornix_right//zmk -S studio-rpc-usb-uart -S nrf52840-nosd -- -DZMK_CONFIG=/ws/config -DSHIELD=settings_reset
  '
ls -l "$repo_dir/firmware"/cornix-*.uf2
