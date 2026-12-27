"""Unit tests for omega import isolation and boundary guards (AUD-025)."""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ["P2PP_HEADLESS"] = "1"
import p2pp.headless  # noqa: E402

sys.modules["p2pp.gui"] = p2pp.headless

import p2pp.omega as omega  # noqa: E402
import p2pp.variables as v  # noqa: E402


def test_omega_imports_in_isolation_without_circular_error():
    code = (
        "import os, sys; os.environ['P2PP_HEADLESS']='1'; "
        "import p2pp.headless; sys.modules['p2pp.gui']=p2pp.headless; "
        "import p2pp.omega; print('OK')"
    )
    res = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert res.returncode == 0, f"STDERR={res.stderr}"
    assert "OK" in res.stdout


def test_p3_zero_splice_with_empty_inputs_used_does_not_crash():
    v.palette3 = True
    v.accessory_mode = False
    v.colors = 4
    v.filament_type = ["PLA", "PLA", "PLA", "PLA"]
    v.filament_color_code = ["FF0000", "00FF00", "0000FF", "FFFF00"]
    v.palette_inputs_used = [False] * 8
    v.spliced_filament_types = []
    v.splice_extruder_position = []
    v.splice_used_tool = []
    v.ping_extruder_position = []
    v.total_material_extruded = 500.0
    v.autoloadingoffset = 0
    meta_s, pal_s = omega.header_generate_omega_palette3(None)
    meta = json.loads(meta_s)
    pal = json.loads(pal_s)
    assert meta["splices"] == 1
    assert meta["inputsUsed"] == 1
    assert pal["drives"][0] == 1


def test_algorithm_create_table_ignores_missing_filament_type():
    v.palette3 = False
    v.palette_plus = False
    v.used_filament_types = []
    v.filament_type = ["PLA", "PETG", "", ""]
    v.splice_used_tool = [0, 1]
    v.splice_algorithm_table = []
    omega.algorithm_create_table()
    assert v.splice_algorithm_table == []


def test_generate_palette_copies_inputs_recalc():
    v.palette3 = True
    v.accessory_mode = False
    v.colors = 4
    v.splice_extruder_position = [150.0, 400.0]
    v.splice_length = [150.0, 250.0]
    v.splice_used_tool = [0, 1]
    v.palette_inputs_used = [True, True, False, False, False, False, False, False]
    v.filament_type = ["PLA", "PLA", "PLA", "PLA"]
    v.used_filament_types = ["PLA"]
    v.spliced_filament_types = ["PLA"]
    v.inputs_recalc = [1, 2, 0, 0, 0, 0, 0, 0]
    v.splice_algorithm_dictionary = {"PLAPLA": (2, 1, 2)}
    pal = json.loads(omega.generate_palette())
    v.inputs_recalc[0] = 99
    assert pal["drives"][0] == 1


def test_o32_default_fallback_and_o40_newline():
    v.reset_run_state()
    v.palette3 = False
    v.palette_plus = False
    v.used_filament_types = ["PLA", "PETG"]
    v.filament_type = ["PLA", "PETG", "", ""]
    v.splice_used_tool = [0, 1]
    v.splice_extruder_position = [150.0, 400.0]
    v.splice_length = [150.0, 250.0]
    v.palette_inputs_used = [True, True, False, False, False, False, False, False]
    v.filament_color_code = ["FF0000", "00FF00", "-", "-"]
    v.printer_profile_string = "0" * 16
    v.autoloadingoffset = 10
    v.splice_algorithm_dictionary = {}
    v.splice_algorithm_table = []
    # Default v.default_splice_algorithm is [0, 0, 0] (list), not an Omega string.
    omega.algorithm_create_table()
    assert v.splice_algorithm_table == ["D12 D0000 D0000 D0000"]
    result = omega.header_generate_omega_palette2("test")
    assert "O40 D10\n" in result["header"]
    v.reset_run_state()


def test_material_before_palette3_and_palette_plus_is_order_independent():
    """MATERIAL_* before PALETTE3/ACCESSORYMODE_MSF must emit valid numeric target values (AUD-039)."""
    import p2pp.psconfig as psconfig

    # Palette 3: MATERIAL_* before PALETTE3 emits integer heat/compression/cooling
    v.reset_run_state()
    v.input_gcode = [
        "; prusaslicer_config = begin",
        "; filament_type = PLA;PETG",
        r"; start_gcode = ;P2PP MATERIAL_DEFAULT_1_2_3\n;P2PP MATERIAL_PLA_PETG_2_1_4\n;P2PP PALETTE3\n;P2PP PRINTERPROFILE=0123456789abcdef0123456789abcdef",
        "; prusaslicer_config = end",
    ]
    psconfig.parse_config_parameters()
    v.palette_inputs_used[0] = True
    v.palette_inputs_used[1] = True
    v.splice_extruder_position = [150.0, 300.0]
    v.splice_used_tool = [0, 1]
    omega.reduce_filament_types()
    algo = omega.generate_algo(0, 1)
    assert algo["heat"] == 2 and isinstance(algo["heat"], int)
    assert algo["compression"] == 1 and isinstance(algo["compression"], int)
    assert algo["cooling"] == 4 and isinstance(algo["cooling"], int)
    # Missing transition falls back to MATERIAL_DEFAULT_1_2_3 as integers
    fallback_algo = omega.generate_algo(1, 0)
    assert (fallback_algo["heat"], fallback_algo["compression"], fallback_algo["cooling"]) == (1, 2, 3)

    # Empty algokey does not raise IndexError
    v.used_filament_types = []
    safe_algo = omega.generate_algo(0, 1)
    assert safe_algo["ingoingId"] == 0 and safe_algo["outgoingId"] == 0

    # Palette+ MSF: MATERIAL_* before ACCESSORYMODE_MSF emits MSF hex-float format
    v.reset_run_state()
    v.input_gcode = [
        "; prusaslicer_config = begin",
        "; filament_type = PLA;PETG",
        r"; start_gcode = ;P2PP MATERIAL_PLA_PETG_2_1_4\n;P2PP ACCESSORYMODE_MSF",
        "; prusaslicer_config = end",
    ]
    psconfig.parse_config_parameters()
    v.splice_used_tool = [0, 1]
    v.splice_algorithm_table = []
    omega.algorithm_create_table()
    assert len(v.splice_algorithm_table) == 1
    assert "," in v.splice_algorithm_table[0] and "D" not in v.splice_algorithm_table[0]
    v.reset_run_state()


if __name__ == "__main__":
    test_omega_imports_in_isolation_without_circular_error()
    test_p3_zero_splice_with_empty_inputs_used_does_not_crash()
    test_algorithm_create_table_ignores_missing_filament_type()
    test_generate_palette_copies_inputs_recalc()
    test_o32_default_fallback_and_o40_newline()
    test_material_before_palette3_and_palette_plus_is_order_independent()
    print("PASS: omega safety tests")
