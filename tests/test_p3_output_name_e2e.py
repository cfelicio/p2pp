"""End-to-end test: P3 output-name warnings reach gui.log_warning.

Runs `p2pp.mcf.p2pp_process_file()` on a minimal Palette 3 G-code fixture so
the post-parse warning loop at `p2pp/mcf.py` is exercised end-to-end.
"""

import os
import sys
import tempfile
import unittest.mock as mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ["P2PP_HEADLESS"] = "1"
import p2pp.headless  # noqa: E402

sys.modules["p2pp.gui"] = p2pp.headless

import p2pp.mcf as mcf  # noqa: E402
import p2pp.variables as v  # noqa: E402

MINIMAL_P3_GCODE = """\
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


def _run_with_env(output_name, host):
    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, "input.gcode")
        out_path = os.path.join(tmpdir, "out.mcfx")
        with open(in_path, "w", encoding="utf-8") as fh:
            fh.write(MINIMAL_P3_GCODE)

        env_updates = {"SLIC3R_PP_OUTPUT_NAME": output_name}
        if host is not None:
            env_updates["SLIC3R_PP_HOST"] = host
        with mock.patch.dict(os.environ, env_updates, clear=False):
            if host is None:
                os.environ.pop("SLIC3R_PP_HOST", None)
            with mock.patch.object(p2pp.headless, "log_warning") as mock_warn:
                try:
                    mcf.p2pp_process_file(in_path, out_path)
                    return [call.args[0] for call in mock_warn.call_args_list]
                finally:
                    v.reset_run_state()


def test_p3_output_name_warnings_reach_gui_log_warning():
    """E2E: missing .mcfx extension and non-File host warn via gui.log_warning."""
    warnings = _run_with_env("C:/prints/job.gcode", "PrusaLink")
    assert any(".mcfx" in w for w in warnings), f"Expected .mcfx warning, got {warnings}"
    assert any("not supported" in w for w in warnings), f"Expected host warning, got {warnings}"


def test_p3_output_name_no_warning_for_valid_name():
    """E2E: valid .mcfx output name with host='File' emits no output-name warning."""
    warnings = _run_with_env("C:/prints/job.mcfx", "File")
    assert not any(".mcfx" in w for w in warnings), f"Unexpected .mcfx warning: {warnings}"
    assert not any("not supported" in w for w in warnings), f"Unexpected host warning: {warnings}"


def test_cli_output_mcfx_without_env_emits_no_extension_warning():
    """When SLIC3R_PP_OUTPUT_NAME is unset, .mcfx check inspects output_file (AUD-041)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, "input.gcode")
        out_path = os.path.join(tmpdir, "out.mcfx")
        with open(in_path, "w", encoding="utf-8") as fh:
            fh.write(MINIMAL_P3_GCODE)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SLIC3R_PP_OUTPUT_NAME", None)
            os.environ.pop("SLIC3R_PP_HOST", None)
            with mock.patch.object(p2pp.headless, "log_warning") as mock_warn:
                try:
                    mcf.p2pp_process_file(in_path, out_path)
                    warnings = [call.args[0] for call in mock_warn.call_args_list]
                finally:
                    v.reset_run_state()
    assert not any(".mcfx" in w for w in warnings), f"Unexpected .mcfx warning: {warnings}"


if __name__ == "__main__":
    test_p3_output_name_warnings_reach_gui_log_warning()
    test_p3_output_name_no_warning_for_valid_name()
    test_cli_output_mcfx_without_env_emits_no_extension_warning()
    print("PASS: e2e P3 output-name warnings reach gui.log_warning")
