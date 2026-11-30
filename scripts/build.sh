#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
qmk_dir="${QMK_DIR:-$repo_dir/.build/qmk}"
revision="$(tr -d '\n' < "$repo_dir/qmk-revision.txt")"
if [[ ! -d "$qmk_dir/.git" ]]; then
  mkdir -p "$qmk_dir"
  git -C "$qmk_dir" init
  git -C "$qmk_dir" remote add origin https://github.com/qmk/qmk_firmware.git
  git -C "$qmk_dir" fetch --depth 1 origin "$revision"
  git -C "$qmk_dir" checkout --detach FETCH_HEAD
fi
if [[ "$(git -C "$qmk_dir" rev-parse HEAD)" != "$revision" ]]; then
  echo "QMK_DIR must point to the revision in qmk-revision.txt" >&2
  exit 1
fi
git -C "$qmk_dir" submodule update --init --depth 1 lib/chibios lib/chibios-contrib lib/printf lib/pico-sdk lib/lufa
mkdir -p "$qmk_dir/keyboards/crkbd/keymaps/chance"
for source_file in "$repo_dir/keymap/"*; do
  target_file="$qmk_dir/keyboards/crkbd/keymaps/chance/$(basename "$source_file")"
  if ! cmp -s "$source_file" "$target_file"; then
    cp "$source_file" "$target_file"
  fi
done
(cd "$qmk_dir" && qmk compile -kb crkbd/rev4_1/standard -km chance)
mkdir -p "$repo_dir/firmware"
cp "$qmk_dir/crkbd_rev4_1_standard_chance.uf2" "$repo_dir/firmware/corne-v4.1-chance.uf2"
python3 "$repo_dir/scripts/verify_recovery.py" "$repo_dir/firmware/corne-v4.1-chance.uf2" --structure-only
if [[ "${VERIFY_RECOVERY:-0}" == 1 ]]; then
  python3 "$repo_dir/scripts/verify_recovery.py" "$repo_dir/firmware/corne-v4.1-chance.uf2" "$qmk_dir/.build/crkbd_rev4_1_standard_chance.elf"
fi
echo "Built $repo_dir/firmware/corne-v4.1-chance.uf2"

