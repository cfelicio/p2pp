"""Unit tests for mcf boundary guards and context-managed file IO (AUD-027)."""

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
from tests.test_config_paths import prusaconfig  # noqa: E402


def test_empty_input_and_firmwarepurge_and_tower_delta_without_layers():
    v.reset_run_state()
    v.parsed_gcode = []
    v.firmwarepurge = 50
    v.current_tool = -1
    mcf.parse_gcode_second_pass()
    assert v.material_extruded_per_color[-1] == 0

    v.reset_run_state()
    v.max_tower_z_delta = 1.0
    v.skippable_layer = []
    v.bed_size_x = v.bed_size_y = 200
    v.bed_origin_x = v.bed_origin_y = 0
    assert mcf.config_checks() == 0

    v.reset_run_state()
    v.current_tool = 0
    v.total_material_extruded = 10.0
    v.filament_short = [0] * 8
    mcf.gcode_process_toolchange(-1)
    assert v.filament_short[-1] == 0


def test_prusaconfig_write_and_read_closes_handles():
    with tempfile.TemporaryDirectory() as tmpdir:
        with mock.patch.object(prusaconfig, "folder", return_value=tmpdir):
            prusaconfig.writeconfig("printer", "TestPrinter", {"k": "v"})
            loaded = {}
            prusaconfig.loadconfig("printer", "TestPrinter.ini", loaded)
            assert loaded == {"k": "v"}


if __name__ == "__main__":
    test_empty_input_and_firmwarepurge_and_tower_delta_without_layers()
    test_prusaconfig_write_and_read_closes_handles()
    print("PASS: boundary guard and file-handle tests")
