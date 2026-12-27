# Code Overview

## [P2PP.py](https://github.com/cfelicio/p2pp/blob/master/P2PP.py)

Repository entry script delegating to `p2pp.main.main()`.

## [p2pp/main.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/main.py)

CLI (`--cli`), configurator (`-config`), and GUI entry-point dispatcher. Installs `p2pp.headless` into `sys.modules["p2pp.gui"]` before importing submodules in headless `--cli` mode.

## [p2pp/p2ppparams.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/p2ppparams.py)

Parses `;P2PP` directives and maps them into `p2pp/variables.py`.

## [p2pp/psconfig.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/psconfig.py)

Scans slicer configuration comments (PrusaSlicer and OrcaSlicer) from the generated G-code.

## [p2pp/gcode.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/gcode.py)

Parses, categorizes, manipulates, and emits G-code commands.

## [p2pp/mcf.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/mcf.py)

Main two-pass post-processing pipeline coordinating parsing, tower/sidewipe handling, Omega/Palette 3 output assembly, and upload.

## [p2pp/omega.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/omega.py)

Generates Palette 2 Omega O-code headers, Palette 2+ `MSF1.4` headers, and Palette 3 `meta.json`/`palette.json` payloads.

## [p2pp/pings.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/pings.py)

Generates connected-mode and accessory-mode ping sequences (including `G2`/`G3` arc splitting).

## [p2pp/p3_upload.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/p3_upload.py)

Handles Palette 3 HTTP upload (both Qt-free headless and interactive GUI) and device web preview.

## [p2pp/sidewipe.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/sidewipe.py)

Implements generic side-wipe, BigBrain3D, and Blobster purge sequences.

## [p2pp/purgetower.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/purgetower.py)

Implements full-purge-reduction tower generation and retraction helpers.

## [p2pp/manualswap.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/manualswap.py)

Implements manual filament swap pause/unpause sequences.

## [p2pp/checkversion.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/checkversion.py)

Performs verified HTTPS version checks against `cfelicio/p2pp`.

## [p2pp/variables.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/variables.py)

Holds per-run state defaults, `reset_run_state()`, and Palette 3 hostname/output-name validation helpers.

## [p2pp/gui.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/gui.py) & [p2pp/headless.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/headless.py)

PyQt5 desktop UI (`gui.py`) and Qt-free headless CLI logging shim (`headless.py`).

## [p2pp/uifiles.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/uifiles.py)

Resolves `.ui` asset paths across local checkout, installed `/usr/share/p2pp`, and packaged bundles.

## [p2pp/formatnumbers.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/formatnumbers.py)

Formats numbers into Mosaic big-endian hexified float and integer notations.

## [p2pp/colornames.py](https://github.com/cfelicio/p2pp/blob/master/p2pp/colornames.py)

Maps hex RGB filament colors to nearest HTML color names.

## [config/](https://github.com/cfelicio/p2pp/tree/master/config)

PyQt5 PrusaSlicer configurator (`config_gui.py`, `prusaconfig.py`, `qdroptarget.py`, `qmulticombo.py`).

## [setup.py](https://github.com/cfelicio/p2pp/blob/master/setup.py)

Packaging configuration for Windows (`cx_Freeze`), macOS (`py2app`), and Linux (`setuptools`/RPM/DEB).
