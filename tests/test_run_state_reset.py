"""Verify consecutive in-process p2pp_process_file() calls are isolated (AUD-016)."""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ["P2PP_HEADLESS"] = "1"
import p2pp.headless  # noqa: E402

sys.modules["p2pp.gui"] = p2pp.headless

import p2pp.mcf as mcf  # noqa: E402
import p2pp.variables as v  # noqa: E402
import version  # noqa: E402
from tests.test_golden_regression import normalize_output  # noqa: E402


def test_sequential_in_process_runs_match_identically():
    inp = os.path.join(ROOT, "tests", "test_inputs", "two_color_logo.gcode")
    with tempfile.TemporaryDirectory() as tmpdir:
        out1 = os.path.join(tmpdir, "run1.gcode")
        out2 = os.path.join(tmpdir, "run2.gcode")
        mcf.p2pp_process_file(inp, out1)
        first_warnings = list(v.process_warnings)
        mcf.p2pp_process_file(inp, out2)
        second_warnings = list(v.process_warnings)

        with open(out1, "r", encoding="utf-8") as fh:
            raw1 = fh.read()
        with open(out2, "r", encoding="utf-8") as fh:
            raw2 = fh.read()

        expected_banner = f";Generated with P2PP version {version.Version}"
        assert expected_banner in raw1, f"Missing version banner in run1: {expected_banner}"
        assert expected_banner in raw2, f"Missing version banner in run2: {expected_banner}"
        assert ";Generated with P2PP version 0.0.0" not in raw1
        assert ";Generated with P2PP version 0.0.0" not in raw2

        text1 = normalize_output(raw1)
        text2 = normalize_output(raw2)

        assert text1 == text2, "Second in-process run differed from first"
        assert first_warnings == second_warnings
        v.reset_run_state()


if __name__ == "__main__":
    test_sequential_in_process_runs_match_identically()
    print("PASS: run state reset test")
