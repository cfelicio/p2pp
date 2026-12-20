"""Verify P3 archive staging does not clobber output-dir sentinels (AUD-015)."""

import concurrent.futures
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from lint_gcode import lint_file  # noqa: E402
from p3_simulator import simulate_file  # noqa: E402

P3_GCODE = """\
G28
T0
;LAYERHEIGHT 0.2
G1 X10 Y10 F3600 E1.0
M104 S0
; EXTRA_CONFIG_VARIABLES
; bed_shape = 0x0,250x0,250x210,0x210
; filament_colour = #FF0000,#00FF00
; filament_diameter = 1.75,1.75
; filament_type = PLA,PLA
; layer_height = 0.2
; first_layer_height = 0.2
; nozzle_diameter = 0.4,0.4
; start_gcode = "G28\\n;P2PP PALETTE3\\n;P2PP PRINTERPROFILE=0123456789abcdef0123456789abcdef\\n;P2PP MATERIAL_DEFAULT_0_0_0\\nM107"
"""


def _run_cli(in_path, out_path):
    res = subprocess.run(
        [sys.executable, os.path.join(ROOT, "P2PP.py"), "--cli", in_path, out_path],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"STDERR={res.stderr}\nSTDOUT={res.stdout}"


def test_sentinels_survive_and_parallel_p3_exports_pass_validators():
    with tempfile.TemporaryDirectory() as tmpdir:
        sentinels = {
            "print.gcode": "SENTINEL_PRINT",
            "meta.json": "SENTINEL_META",
            "palette.json": "SENTINEL_PALETTE",
            "thumbnail.png": "SENTINEL_THUMB",
        }
        for name, content in sentinels.items():
            with open(os.path.join(tmpdir, name), "w", encoding="utf-8") as fh:
                fh.write(content)

        in_path = os.path.join(tmpdir, "job.gcode")
        with open(in_path, "w", encoding="utf-8") as fh:
            fh.write(P3_GCODE)

        out1 = os.path.join(tmpdir, "one.mcfx")
        out2 = os.path.join(tmpdir, "two.mcfx")
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(_run_cli, in_path, out1)
            f2 = pool.submit(_run_cli, in_path, out2)
            f1.result()
            f2.result()

        for out in (out1, out2):
            assert lint_file(out) == [], lint_file(out)
            assert simulate_file(out) == [], simulate_file(out)

        for name, expected in sentinels.items():
            with open(os.path.join(tmpdir, name), "r", encoding="utf-8") as fh:
                assert fh.read() == expected, f"Sentinel {name} was modified"

        assert set(os.listdir(tmpdir)) == set(sentinels) | {"job.gcode", "one.mcfx", "two.mcfx"}


if __name__ == "__main__":
    test_sentinels_survive_and_parallel_p3_exports_pass_validators()
    print("PASS: P3 archive staging safety test")
