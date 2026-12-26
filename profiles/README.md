# Palette Printer Profiles

Printer profiles for PrusaSlicer (verified against 2.9.8) and OrcaSlicer configured for use with P2PP.

## Installation

### PrusaSlicer (GUI)
1. Open PrusaSlicer
2. Go to **File > Import > Import Config Bundle**
3. Select `prusaslicer/Palette2.ini` (Palette 2) or `prusaslicer/Palette3.ini` (Palette 3 / 3 Pro)
4. Replace placeholder values (`<your-printer-profile-id>`, `<palette-ip>`) in **Printer Settings > Custom G-code > Start G-code**
5. Confirm **Supports binary G-code** (`binary_gcode = 0`) remains disabled under **Printer Settings > General > Firmware**

### OrcaSlicer
1. Open OrcaSlicer
2. Go to **File > Import > Import Config(s)**
3. Select the appropriate `.ini` file from `orcaslicer/`

## Profiles

| File | Slicer | Format | Palette | Highlights |
|------|--------|--------|---------|------------|
| `prusaslicer/Palette2.ini` | PrusaSlicer | Config bundle (`[printer]`/`[print]`/`[filament]`) | Palette 2 | Single-line `\n`-escaped custom G-code, `binary_gcode = 0`, relative E, ping/splice & material presets |
| `prusaslicer/Palette3.ini` | PrusaSlicer | Config bundle (`[printer]`/`[print]`/`[filament]`) | Palette 3 / 3 Pro | `PALETTE3_PRO`, `640x480/PNG` thumbnail, `P3_UPLOADFILE`, `binary_gcode = 0`, relative E, material presets |
| `prusaslicer/Palette3-cli.ini` | PrusaSlicer CLI (`--load`) | Flat config (no `[section]` headers) | Palette 3 / 3 Pro | Headless CI profile (omits upload directives, 32-char `PRINTERPROFILE`, `binary_gcode = 0`) |
| `orcaslicer/Palette2.ini` | OrcaSlicer | Config | Palette 2 | Ping/splice & material presets |
| `orcaslicer/Palette3.ini` | OrcaSlicer | Config | Palette 3 | `PALETTE3_PRO`, P3 settings, material presets |

## P2PP Directives

Profiles include `;P2PP` directives in `start_gcode` that configure P2PP behavior:
- `PALETTE3` / `PALETTE3_PRO` — select Palette 3 / Palette 3 Pro (omit for Palette 2)
- `PRINTERPROFILE` — 16-char (Palette 2) or 32-char (Palette 3) hex printer profile ID
- `LINEARPINGLENGTH` — ping interval in mm
- `SPLICEOFFSET` — splice offset in mm
- `MATERIAL_*` — material splice parameters

## CI Usage

PrusaSlicer's `--load` flag requires a flat config without `[section]` headers, so CI uses `Palette3-cli.ini`:

```bash
prusa-slicer --export-gcode --load profiles/prusaslicer/Palette3-cli.ini --output out.gcode model.stl
python3 P2PP.py --cli out.gcode out.mcfx
python3 tests/lint_gcode.py out.mcfx
python3 tests/p3_simulator.py --min-splice 70 --min-first-splice 100 --ping-length 350 out.mcfx
```
