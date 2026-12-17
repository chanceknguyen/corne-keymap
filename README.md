# Chance's Corne keymap

Personal 42-key Corne v4.1 layout, reconstructed from the firmware on the connected keyboard on November 30, 2026. QWERTY with Miryoku-style thumb layers and home-row modifiers, plus dedicated outer Shift keys.

## Layout

```
  —    Q    W    E    R    T       Y    U    I    O    P    —
  —    A    S    D    F    G       H    J    K    L    '    —
Shift  Z    X    C    V    B       N    M    ,    .    /  Shift
              Esc Space Tab     Enter Bksp Delete
```

Hold A / ' for GUI (Command on macOS), S / L for Alt (Option), and D / K for Control. F and J are plain letters. The four unused outer keys remain unassigned.

Thumb keys, from left to right:

| Tap | Hold |
| --- | --- |
| Escape | Media and lighting |
| Space | Navigation |
| Tab | Mouse |
| Enter | Symbols |
| Backspace | Numbers |
| Delete | Function keys |

The exact recovered bindings for all seven layers are in `backups/recovered-keymap.c` and `backups/recovered-layout.json`. Edit `keymap/keymap.c` for future changes. Shift is now available on both outer bottom keys on every layer; the recovered firmware only assigned those keys on the base layer. Legacy lighting keycodes were translated to current QMK RGB Matrix equivalents. Other physical key bindings were retained, including the unusual navigation and mouse bindings.

## Hardware and provenance

- Target: `crkbd/rev4_1/standard`, layout `LAYOUT_split_3x6_3`.
- The connected controller reports RP2040 B2 with 16 MiB flash.
- Installed USB descriptors: manufacturer `foostan`, product `Corne v4`, VID `0x4653`, PID `0x0004`, device version `0x0410` (4.1.0).
- The seven-layer keymap was found at flash offset `0xDCBA`, with an 8-row, 7-column matrix. The unused extension positions are retained in `backups/recovered-matrix.json`; they are outside this 42-key layout.
- An older local Miryoku QMK checkout was found, but it contained no custom changes and did not support Corne v4. Its source was not treated as the original firmware source.
- This is recovered keymap data, not recovered original C source. Original tap/hold timing, callbacks, lighting state, and build flags cannot be established from the keymap table alone. This build explicitly uses a 200 ms tapping term and otherwise uses the pinned QMK target's defaults.
- The backup covers only the half connected during recovery. Do not assume the other half has identical saved state.

Hardware references: [Corne](https://github.com/foostan/crkbd), [QMK Corne support](https://github.com/qmk/qmk_firmware/tree/master/keyboards/crkbd), [Miryoku](https://github.com/manna-harbour/miryoku).

## Build

The QMK source revision is pinned in `qmk-revision.txt`. The GitHub Actions workflow compiles a UF2 after keymap changes; download `corne-v4.1-chance` from the run's artifacts.

For a local build, install a complete Arm bare-metal toolchain (including newlib), Git, Make, and Python, then:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install qmk==1.2.0
bash scripts/build.sh
```

The result is `firmware/corne-v4.1-chance.uf2`. Build dependencies stay in `.build/` and are ignored by Git. Set `QMK_DIR` to reuse a checkout at the pinned revision.

Every build checks the RP2040 UF2 structure. The initial build also passed a comparison of all 294 physical key positions across seven layers against the recovered matrix, allowing only the documented Shift changes and RGB keycode translations. Run `VERIFY_RECOVERY=1 bash scripts/build.sh` to repeat that baseline comparison. Leave that option off after making intentional keymap changes.

## Flash both halves

1. Disconnect USB power before changing the TRRS connection between halves.
2. Connect one half over USB and enter its bootloader with the board's Boot/Reset controls. It should mount as `RPI-RP2`.
3. Copy `firmware/corne-v4.1-chance.uf2` to that drive; it will reboot.
4. Repeat for the other half using the same UF2. Reconnect the halves with USB power disconnected, then reconnect USB.
5. Check letters on both halves, both Shift keys, each thumb tap/hold, modifier shortcuts, and navigation/mouse/media layers.

Current installation (November 30, 2026): only the left half was reflashed. The right half retained its existing firmware, and the user confirmed that the keyboard works. No right-half reflash was needed.

For future updates, QMK versions can change the split transport. If the halves stop communicating after an update, install the same build on both halves.

## Cornix

The same layout also runs on a Cornix (Jezail Funder) as ZMK firmware. The Cornix ships with RMK + Vial firmware, which can't match the Corne's feel because of an open RMK bug ([rmk-rs/rmk#1402](https://github.com/rmk-rs/rmk/issues/1402)). A home-row mod key pressed while a thumb layer key is still deciding keeps its base-layer action, so Space+K types `k` instead of Down, and Enter+A types `a` instead of `:`.

The ZMK keymap is `cornix/cornix.keymap`. Its seven layers match `keymap/keymap.c`, except that the RGB keys are empty. The Cornix's extra keys work like this:

- The three keys below each bottom row do nothing, except on the function layer.
- The left encoder turns volume and clicks to mute.
- The right encoder scrolls and clicks as the middle mouse button.

The timing follows the QMK build: a 200 ms tapping term and a 200 ms quick tap. Home-row mods use `tap-preferred`, ZMK's equivalent of QMK's default. Thumb layer keys use `balanced`, ZMK's equivalent of permissive hold.

### Bluetooth and output controls

Hold Delete (the right outer thumb key) and press with the left hand. The channel keys match the Bluetooth legends on the stock keycaps:

| Key (stock legend) | Action |
| --- | --- |
| Caps, left of A | Bluetooth channel 1 |
| Shift, left of Z | Bluetooth channel 2 |
| Ctrl, below left Shift | Bluetooth channel 3 |
| Win, below Z | Forget the pairing on the current channel |
| Tab, left of Q | Switch output between USB and Bluetooth |

While Delete is held, left Shift selects channel 2, so use right Shift for shifted function keys.

To pair another computer, switch to a free channel and pick the Cornix in that computer's Bluetooth settings. To re-pair a channel, select it, forget its pairing, then pair again.

### Build the Cornix firmware

Builds run in ZMK's Docker image, so only Docker is needed:

```sh
bash scripts/build-cornix.sh
```

The firmware lands in `firmware/`: `cornix-left.uf2`, `cornix-right.uf2` and `cornix-settings-reset.uf2`. ZMK and the [Cornix board module](https://github.com/hitsmaxft/zmk-keyboard-cornix) are pinned in `cornix/west.yml`. The first build downloads them into a Docker volume named `cornix-zmk-workspace`, and later builds reuse it.

### Flash the Cornix

Each half is flashed over USB with a data cable. Bluetooth can't install firmware. The Cornix's bootloader can't be overwritten, so a half can always be flashed again.

To enter the bootloader, double-tap the half's reset button. A drive named `cornix` appears. Drag a `.uf2` file onto it and wait for the drive to disappear on its own. If Finder says the drive is read-only, eject it and double-tap reset again.

1. Plug in the left half. Enter the bootloader and drag `cornix-settings-reset.uf2`. Enter the bootloader again and drag `cornix-left.uf2`. Unplug it.
2. Plug in the right half. Enter the bootloader and drag `cornix-settings-reset.uf2`. Enter the bootloader again and drag `cornix-right.uf2`. Unplug it.
3. Switch both halves off, then on, so they pair with each other.
4. On the computer, remove the old Cornix from its Bluetooth settings, then pair the new one.

Never flash `cornix-left.uf2` on the right half. The halves only work as one left and one right.

After flashing, check that both encoders turn the right way. If one is reversed, swap the two values for that encoder in the `ENCODERS` line of `cornix/cornix.keymap` and rebuild.

To change keys without rebuilding, open [ZMK Studio](https://zmk.studio) in Chrome and connect over USB (left half) or Bluetooth. Studio can't change timing, which needs a rebuild and a flash of the left half.

### Going back to stock RMK

The stock RMK V1.6 firmware is `V1.6.zip` in the board module's [rmkfw folder](https://github.com/hitsmaxft/zmk-keyboard-cornix/tree/main/rmkfw). On each half, flash `cornix-settings-reset.uf2`, then that half's stock file. Then re-pair the halves and the computer as above.

On stock RMK, `scripts/cornix_sync.py` writes `keymap/keymap.c` to the keyboard over Bluetooth or USB through Vial's protocol, then reads it back to verify:

```sh
python3 -m venv .venv && .venv/bin/pip install hidapi
.venv/bin/python scripts/cornix_sync.py
```

It sets the closest RMK timing: a 200 ms tapping term with permissive hold. Hold on other key press, chordal hold and flow tap are off, because each of them made typing worse on RMK. `backups/cornix-stock.json` holds the factory keymap and settings. Restore them with `--restore backups/cornix-stock.json`.

## Original firmware backup

`backups/connected-half-original.bin` is a complete 16 MiB flash image read with `picotool save -a -v`; the save passed verification against the connected controller. Its SHA-256 is in `backups/SHA256SUMS`.

To restore the backed-up half, connect it in bootloader mode and run:

```sh
picotool load -v -t bin -o 0x10000000 backups/connected-half-original.bin
picotool reboot
```

This writes the whole saved flash, including saved settings. Use it for the original backed-up half. The editable keymap and pinned build are the maintainable source going forward; keep the backup as a recovery copy.
