#!/usr/bin/env python3
"""Check all 294 physical bindings in a compiled UF2 against the recovery."""
import json
from pathlib import Path
import struct
import subprocess
import sys

root = Path(__file__).resolve().parent.parent
if len(sys.argv) != 3:
    raise SystemExit('Usage: verify_recovery.py firmware.uf2 firmware.elf|--structure-only')
uf2 = Path(sys.argv[1])
data = uf2.read_bytes()
assert len(data) % 512 == 0, 'Incomplete UF2 blocks'
memory = {}
for offset in range(0, len(data), 512):
    block = data[offset:offset + 512]
    magic0, magic1, flags, address, size, number, count, family = struct.unpack_from('<8I', block)
    assert (magic0, magic1) == (0x0A324655, 0x9E5D5157)
    assert struct.unpack_from('<I', block, 508)[0] == 0x0AB16F30
    assert flags & 0x2000 and family == 0xE48BFF56, 'Expected RP2040 UF2'
    assert size <= 476 and 0x10000000 <= address < 0x11000000
    for i, value in enumerate(block[32:32 + size]):
        memory[address + i] = value

if sys.argv[2] == '--structure-only':
    print('PASS: RP2040 UF2 structure validated.')
    raise SystemExit(0)
elf = Path(sys.argv[2])
symbols = subprocess.check_output(['arm-none-eabi-nm', '-S', '--defined-only', str(elf)], text=True)
entry = next(line.split() for line in symbols.splitlines() if line.split()[-1] == 'keymaps')
address, size = int(entry[0], 16), int(entry[1], 16)
assert size == 7 * 8 * 7 * 2, 'Unexpected keymap dimensions'
compiled = bytes(memory[address + i] for i in range(size))
recovered = json.loads((root / 'backups/recovered-matrix.json').read_text())['layers']
lighting_updates = {0x7820: 0x7842, 0x7821: 0x7843, 0x7823: 0x7845, 0x7825: 0x7847}
physical_positions = [(r, c) for r in (0, 1, 2, 4, 5, 6) for c in range(6)]
physical_positions += [(r, c) for r in (3, 7) for c in (3, 4, 5)]
checked = 0
for layer, (name, rows) in enumerate(recovered.items()):
    for row, col in physical_positions:
        expected = lighting_updates.get(rows[row][col], rows[row][col])
        if (row, col) in ((2, 0), (6, 0)):
            expected = 0xE1 if row == 2 else 0xE5
        actual = struct.unpack_from('<H', compiled, (layer * 56 + row * 7 + col) * 2)[0]
        assert actual == expected, f'{name}[{row},{col}]: {actual:#06x} != {expected:#06x}'
        checked += 1
print(f'PASS: RP2040 UF2 validated; {checked} physical layer bindings match recovery plus documented changes.')
