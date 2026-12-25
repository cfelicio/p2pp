"""Verify P3 archive staging does not clobber output-dir sentinels (AUD-015)."""

import concurrent.futures
import os
import subprocess
import sys
import tempfile
import unittest.mock as mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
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

P3_ACCESSORY_GCODE = P3_GCODE.replace(
    ";P2PP PALETTE3\\n",
    ";P2PP PALETTE3\\n;P2PP ACCESSORYMODE_MAFX\\n",
)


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


def test_bare_relative_output_stages_in_target_dir_not_system_temp():
    """Bare relative .mcfx/.mafx paths must stage in CWD, never dir=None (AUD-037)."""
    os.environ["P2PP_HEADLESS"] = "1"
    import p2pp.headless

    sys.modules["p2pp.gui"] = p2pp.headless
    import p2pp.mcf as mcf
    import p2pp.variables as v

    real_tempdir = tempfile.TemporaryDirectory
    real_mkstemp = tempfile.mkstemp

    with tempfile.TemporaryDirectory() as tmpdir:
        expected_dir = os.path.abspath(tmpdir)
        mcfx_in = os.path.join(tmpdir, "job.gcode")
        mafx_in = os.path.join(tmpdir, "acc.gcode")
        with open(mcfx_in, "w", encoding="utf-8") as fh:
            fh.write(P3_GCODE)
        with open(mafx_in, "w", encoding="utf-8") as fh:
            fh.write(P3_ACCESSORY_GCODE)

        recorded_dirs = []

        def spy_tempdir(*args, **kwargs):
            recorded_dirs.append(kwargs.get("dir"))
            return real_tempdir(*args, **kwargs)

        def spy_mkstemp(*args, **kwargs):
            recorded_dirs.append(kwargs.get("dir"))
            return real_mkstemp(*args, **kwargs)

        prev_cwd = os.getcwd()
        try:
            os.chdir(tmpdir)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("SLIC3R_PP_OUTPUT_NAME", None)
                os.environ.pop("SLIC3R_PP_HOST", None)
                with mock.patch.object(mcf.tempfile, "TemporaryDirectory", side_effect=spy_tempdir), \
                     mock.patch.object(mcf.tempfile, "mkstemp", side_effect=spy_mkstemp):
                    mcf.p2pp_process_file(mcfx_in, "bare_job.mcfx")
                    mcf.p2pp_process_file(mafx_in, "bare_acc.gcode")
            assert lint_file(os.path.join(tmpdir, "bare_job.mcfx")) == []
            assert simulate_file(os.path.join(tmpdir, "bare_job.mcfx")) == []
            assert lint_file(os.path.join(tmpdir, "bare_acc.mafx")) == []
            assert simulate_file(os.path.join(tmpdir, "bare_acc.mafx")) == []
        finally:
            os.chdir(prev_cwd)
            v.reset_run_state()

        assert recorded_dirs, "Expected TemporaryDirectory/mkstemp calls"
        assert all(d == expected_dir for d in recorded_dirs), (
            f"Expected all staging dirs to equal {expected_dir!r}, got {recorded_dirs!r}"
        )


if __name__ == "__main__":
    test_sentinels_survive_and_parallel_p3_exports_pass_validators()
    test_bare_relative_output_stages_in_target_dir_not_system_temp()
    print("PASS: P3 archive staging safety test")
