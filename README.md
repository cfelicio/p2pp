# p2pp - **Palette2 Post Processing tool for PrusaSlicer/Slic3r PE**

> **Fork note:** This is Carlos Felicio's fork of
> [vhspace/p2pp](https://github.com/vhspace/p2pp). It adds full PrusaSlicer
> 2.8/2.9.8 compatibility, modernized CI/security checks, and a portable
> Windows build in GitHub Actions releases.

[![Donate](https://img.shields.io/badge/Donate-PayPal-green.svg)](https://www.paypal.com/cgi-bin/webscr?cmd=_donations&business=ballew@sublinear.net&lc=EU&item_name=Donation+to+P2PP+Developer&no_note=0&cn=&currency_code=USD&bn=PP-DonationsBF:btn_donateCC_LG.gif:NonHosted)
[![Release](https://img.shields.io/github/v/release/cfelicio/p2pp)](https://github.com/cfelicio/p2pp/releases)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/cfelicio/p2pp/pulls)
[![Build](https://img.shields.io/github/actions/workflow/status/cfelicio/p2pp/build.yml?branch=master&label=build)](https://github.com/cfelicio/p2pp/actions/workflows/build.yml)
[![Docs](https://img.shields.io/badge/docs-online-blue)](https://vhspace.github.io/p2pp/)
[![Stars](https://img.shields.io/github/stars/cfelicio/p2pp?style=social)](https://github.com/cfelicio/p2pp/stargazers)
[![Discord](https://img.shields.io/badge/Discord-Join%20chat-5865F2?logo=discord&logoColor=white)](https://discord.gg/gg6DeK9Qfs)

[![Palette 2](https://img.shields.io/badge/Palette%202-supported-blueviolet)](https://github.com/cfelicio/p2pp)
[![Palette 3](https://img.shields.io/badge/Palette%203-supported-blueviolet)](https://github.com/cfelicio/p2pp)
[![Multi-color](https://img.shields.io/badge/multi--color-printing-ffcc00)](https://github.com/cfelicio/p2pp)
[![Multi-material](https://img.shields.io/badge/multi--material-post--processing-ffcc00)](https://github.com/cfelicio/p2pp)
[![PrusaSlicer](https://img.shields.io/badge/PrusaSlicer-supported-orange)](https://github.com/cfelicio/p2pp)

## Getting started

Have a look at the [P2PP Docs](https://vhspace.github.io/p2pp/) to get you started.

Pre-built slicer profiles for PrusaSlicer and OrcaSlicer (Palette 2 & 3) are available
in [`profiles/`](profiles/README.md).

## Portable Windows build

Every Windows release includes a portable ZIP as well as the MSI installer:

- `P2PP-v10.2.7-windows-portable.zip` — extract it and run `P2PP.exe`.
- The portable build bundles Python, PyQt, and the application files; it does not
  install a system Python or change a system Qt installation.
- Use the MSI if you want Start Menu integration and normal uninstall support.
- Use the portable ZIP if you want to test or run P2PP alongside an existing
  PrusaSlicer/Python setup without mixing dependencies.

If you run P2PP from a fresh source checkout, generate the Qt resource module
before launching the GUI:

```bash
pyrcc5 -o image_rc.py image.qrc
```

The GitHub Actions packaging jobs do this automatically before building the GUI,
MSI, DMG, and portable ZIP. The Windows packaging workflow also copies the
Microsoft Visual C++ runtime DLLs into the GUI bundle, so the portable ZIP does
not silently depend on a separately installed VC++ redistributable.

## PrusaSlicer 2.8 / 2.9.8 compatibility

This fork is verified against PrusaSlicer 2.9.8 (as well as 2.8.x and earlier
releases) and is covered by `tests/test_psconfig_29.py` and
`tests/test_prusaslicer_298_compat.py`:

- **Config comments:** Accepts both semicolon- and comma-separated lists,
  preserves per-extruder color slots when `extruder_colour` is empty or sparse,
  parses top-of-file version banners (with or without `+build` suffixes) even
  when `; EXTRA_CONFIG_VARIABLES` is present, supports multi-day time estimates
  (`d`/`h`/`m`/`s`), handles fractional `wiping_volumes_matrix` values, and
  avoids spurious zero-retraction warnings from `retract_length_toolchange = 0`.
- **Binary G-code (`.bgcode`):** PrusaSlicer 2.7+/2.9.8 enables binary G-code by
  default on many Prusa printer profiles. P2PP detects `.bgcode` input cleanly
  and instructs you to disable *Supports binary G-code* (`binary_gcode = 0`).
- **Wipe tower & brim:** Automatically measures the wipe tower from
  `;TYPE:Wipe tower` moves when `wipe_tower_x`/`wipe_tower_y` are omitted
  (removed from `; prusaslicer_config` in PrusaSlicer 2.9.0+) and generates the
  `FULLPURGEREDUCTION` brim without requiring legacy `BRIM END` comments.
- **Thumbnails:** Ignores QOI/JPG thumbnail blocks (`; thumbnail_QOI`,
  `; thumbnail_JPG`) and extracts the largest PNG thumbnail for Palette 3.
- **Arc fitting & profiles:** Splits `G2`/`G3` circular arcs accurately during
  accessory-mode pings, ships valid PrusaSlicer 2.9.8 `.ini` config bundles in
  `profiles/prusaslicer/`, and fixes the Configurator's `post_process` key,
  path quoting, `binary_gcode = 0`, and 32-character Palette 3 profile IDs.


## Contributing

PRs are welcome; PR reviewers are needed.

CI runs automatically: builds run on every push and pull request via GitHub Actions, and releases are built automatically when a tag is pushed (or triggered manually via workflow dispatch).

## Make a donation...

If you like this software and want to support its development you can make a small donation to support further development of P2PP.

[![Donate](https://img.shields.io/badge/Donate-PayPal-green.svg)](https://www.paypal.com/cgi-bin/webscr?cmd=_donations&business=ballew@sublinear.net&lc=EU&item_name=Donation+to+P2PP+Developer&no_note=0&cn=&currency_code=USD&bn=PP-DonationsBF:btn_donateCC_LG.gif:NonHosted)

P2PP is sponsored by [VHSpace](https://vhspace.org), a community created by [chatresearch.org](https://chatresearch.org), a Washington state non-profit organization.

EIN: 83-1602344

Donations may be tax-deductible in some jurisdictions. Please consult your tax advisor.



## **Good luck & happy printing !!!**





