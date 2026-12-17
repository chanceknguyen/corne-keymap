#!/usr/bin/env python3
"""Write keymap/keymap.c to a Cornix running its stock RMK + Vial firmware, over USB or Bluetooth."""
import argparse
import itertools
import json
import re
import struct
import urllib.request
from pathlib import Path

import hid

REPO = Path(__file__).resolve().parent.parent
LAYERS, ROWS, COLS = 10, 8, 7
ENCODER_PUSH = {(2, 6): 0x00A8, (5, 6): 0x00D3}
BT0, BT1, BT2, NEXT_BT, PREV_BT, CLR_BT, USB_BLE_SWITCH, CLR_PEER = range(0x7E00, 0x7E08)
KC_LSFT = 0xE1
FUN_LAYER_EXTRAS = {(1, 0): BT0, (2, 0): BT1, (3, 0): BT2, (0, 0): USB_BLE_SWITCH, (3, 1): CLR_BT}
MODS = {"LCTL": 0x01, "LSFT": 0x02, "LALT": 0x04, "LGUI": 0x08}
NO_RGB_ON_CORNIX = "RM_"
TAPPING_TERM, PERMISSIVE_HOLD, HOLD_ON_OTHER_KEY_PRESS, CHORDAL_HOLD, FLOW_TAP = 7, 22, 23, 26, 27
SETTINGS = {TAPPING_TERM: 200, HOLD_ON_OTHER_KEY_PRESS: 0, PERMISSIVE_HOLD: 1, CHORDAL_HOLD: 0, FLOW_TAP: 0}
ONE_BYTE_SETTINGS = {PERMISSIVE_HOLD, HOLD_ON_OTHER_KEY_PRESS, CHORDAL_HOLD}


def qmk_keycodes():
    revision = (REPO / "qmk-revision.txt").read_text().strip()
    cached = REPO / ".build" / f"keycodes-{revision}.h"
    if not cached.exists():
        cached.parent.mkdir(exist_ok=True)
        url = f"https://raw.githubusercontent.com/qmk/qmk_firmware/{revision}/quantum/keycodes.h"
        cached.write_bytes(urllib.request.urlopen(url).read())
    return {m[1]: int(m[2], 16) for m in re.finditer(r"^\s+(\w+)\s*=\s*(0x[0-9A-Fa-f]+)", cached.read_text(), re.M)}


def split_args(text):
    args, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        depth += ch == "("
        depth -= ch == ")"
        if ch == "," and depth == 0:
            args.append(text[start:i].strip())
            start = i + 1
    return args + [text[start:].strip()]


def corne_layers():
    source = (REPO / "keymap" / "keymap.c").read_text()
    names = [n.strip() for n in re.search(r"enum layers \{([^}]*)\}", source)[1].split(",")]
    bodies = dict(re.findall(r"\[(\w+)\] = LAYOUT_split_3x6_3\((.*?)\n    \)", source, re.S))
    return names, [split_args(bodies[name]) for name in names]


def encode(token, keycodes, layer_index):
    if token.startswith(NO_RGB_ON_CORNIX):
        return 0
    call = re.fullmatch(r"(\w+)\((.*)\)", token)
    if not call:
        return keycodes[token]
    fn, args = call[1], split_args(call[2])
    if fn == "LT":
        return 0x4000 | layer_index[args[0]] << 8 | encode(args[1], keycodes, layer_index)
    if fn.endswith("_T"):
        return 0x2000 | MODS[fn[:-2]] << 8 | encode(args[0], keycodes, layer_index)
    return MODS[fn] << 8 | encode(args[0], keycodes, layer_index)


def cornix_position(corne_index):
    row, col = divmod(corne_index, 12)
    if row < 3:
        return (row, col) if col < 6 else (row + 4, 11 - col)
    thumb = corne_index - 36
    return (3, 3 + thumb) if thumb < 3 else (7, 8 - thumb)


def target_matrix():
    keycodes = qmk_keycodes()
    names, layers = corne_layers()
    layer_index = {name: i for i, name in enumerate(names)}
    matrix = [[[0] * COLS for _ in range(ROWS)] for _ in range(LAYERS)]
    for layer, keys in enumerate(layers):
        assert len(keys) == 42, f"{names[layer]} has {len(keys)} keys"
        for i, token in enumerate(keys):
            row, col = cornix_position(i)
            matrix[layer][row][col] = encode(token, keycodes, layer_index)
    for (row, col), code in FUN_LAYER_EXTRAS.items():
        assert matrix[layer_index["FUN"]][row][col] in (0, KC_LSFT), f"FUN ({row},{col}) is already assigned"
        matrix[layer_index["FUN"]][row][col] = code
    for layer in matrix:
        for (row, col), code in ENCODER_PUSH.items():
            layer[row][col] = code
    return matrix


class Cornix:
    def __init__(self):
        devices = [d for d in hid.enumerate() if d["product_string"] == "Cornix" and d["usage_page"] == 0xFF60]
        assert devices, "No Cornix found. Connect it over USB or Bluetooth."
        self.dev = hid.device()
        self.dev.open_path(devices[0]["path"])
        assert self.command(0x11)[1] == LAYERS, "Unexpected layer count"

    def command(self, *payload):
        self.dev.write(bytes([0, *payload]) + bytes(32 - len(payload)))
        return bytes(self.dev.read(32, 2000))

    def read_matrix(self):
        size = LAYERS * ROWS * COLS * 2
        data = b"".join(self.command(0x12, off >> 8, off & 0xFF, n)[4 : 4 + n] for off, n in chunks(size))
        codes = struct.unpack(f">{size // 2}H", data)
        return [[list(codes[(l * ROWS + r) * COLS :][:COLS]) for r in range(ROWS)] for l in range(LAYERS)]

    def write_matrix(self, matrix):
        current = self.read_matrix()
        for layer, row, col in itertools.product(range(LAYERS), range(ROWS), range(COLS)):
            code = matrix[layer][row][col]
            if code != current[layer][row][col]:
                self.command(0x05, layer, row, col, code >> 8, code & 0xFF)

    def read_setting(self, qsid):
        reply = self.command(0xFE, 0x0A, qsid & 0xFF, qsid >> 8)
        return reply[1] if qsid in ONE_BYTE_SETTINGS else struct.unpack("<H", reply[1:3])[0]

    def write_setting(self, qsid, value):
        width = 1 if qsid in ONE_BYTE_SETTINGS else 2
        self.command(0xFE, 0x0B, qsid & 0xFF, qsid >> 8, *value.to_bytes(width, "little"))


def chunks(size, step=28):
    return [(off, min(step, size - off)) for off in range(0, size, step)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path, help="save the keyboard's current keymap and settings here first")
    parser.add_argument("--restore", type=Path, help="write a saved backup instead of keymap.c")
    args = parser.parse_args()
    keyboard = Cornix()
    if args.backup:
        saved = {"keymap": keyboard.read_matrix(), "settings": {q: keyboard.read_setting(q) for q in SETTINGS}}
        args.backup.write_text(json.dumps(saved) + "\n")
    if args.restore:
        saved = json.loads(args.restore.read_text())
        matrix, settings = saved["keymap"], {int(q): v for q, v in saved["settings"].items()}
    else:
        matrix, settings = target_matrix(), SETTINGS
    keyboard.write_matrix(matrix)
    for qsid, value in settings.items():
        keyboard.write_setting(qsid, value)
    assert keyboard.read_matrix() == matrix, "Keymap read back from the keyboard does not match"
    assert {q: keyboard.read_setting(q) for q in settings} == settings, "Settings read back do not match"
    print("Cornix keymap and settings written and verified.")


if __name__ == "__main__":
    main()
