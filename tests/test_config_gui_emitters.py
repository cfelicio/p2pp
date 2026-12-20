"""Unit tests for config_gui directive emission and removal (AUD-005, AUD-022)."""

import os
import sys
import tempfile
import types
import unittest.mock as mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ["P2PP_HEADLESS"] = "1"
import p2pp.headless  # noqa: E402

sys.modules["p2pp.gui"] = p2pp.headless

import p2pp.p2ppparams as params  # noqa: E402
import p2pp.variables as v  # noqa: E402
from tests.test_config_paths import _make_fake_form, config_gui  # noqa: E402


def test_linearping_directive_emits_and_removes_correct_spelling():
    form = _make_fake_form(printerprofile="0" * 16, linearping="425")
    form.linearping_enable.setChecked(True)
    form.backup = types.SimpleNamespace(isChecked=lambda: True)
    form.toolBox = mock.MagicMock()
    form.log = mock.MagicMock()

    written = {}
    configs = {"printers": {"MyPrinter": {"start_gcode": ";P2PP LINEARPINGLENGTH=350\\nG28", "retract_before_travel": "1,1,1,1"}}, "prints": {}, "filaments": {}}

    def fake_write(kind, name, store):
        written[name] = dict(store)

    with tempfile.TemporaryDirectory() as tmpdir:
        cfile = os.path.join(tmpdir, "lastconf.conf")
        with mock.patch.object(config_gui, "config_file", return_value=cfile), \
             mock.patch.object(config_gui, "form", form), \
             mock.patch.object(config_gui, "configs", configs), \
             mock.patch.object(config_gui.conf, "writeconfig", side_effect=fake_write):
            config_gui.on_config()

    start_gcode = written["P2PP - Basic -MyPrinter"]["start_gcode"]
    assert "LINEARPINGLENGTHT" not in start_gcode
    assert ";P2PP LINEARPINGLENGTH=425" in start_gcode
    assert ";P2PP LINEARPINGLENGTH=350" not in start_gcode

    v.ping_interval = 350
    v.ping_length_multiplier = 1.03
    for line in start_gcode.split("\\n"):
        m = v.regex_p2pp.match(line)
        if m and not m.group(1).startswith("MATERIAL"):
            params.check_config_parameters(m.group(1), m.group(2))
    assert v.ping_interval == 425.0
    assert v.ping_length_multiplier == 1.0


def test_config_gui_sibling_emitter_and_validation_fixes():
    form = _make_fake_form(printerprofile="0" * 16, linearping="")
    form.backup = types.SimpleNamespace(isChecked=lambda: True)
    form.toolBox = mock.MagicMock()
    form.log = mock.MagicMock()
    form.sidewipe_enable.setChecked(True)
    form.sw_miny.setText("50")
    form.sw_maxy.setText("50")
    form.sw_wipeFeedrate.setText("5000")
    form.bb_enable.setChecked(True)
    form.bb3d_fanoffdelay.setText("250")
    form.fullpurge_enable.setChecked(True)
    form.fp_autoadd.setChecked(True)
    form.accmode_p2.setChecked(True)

    written = {}
    configs = {"printers": {"MyPrinter": {"start_gcode": "G28", "retract_before_travel": "1,1,1,1"}}, "prints": {}, "filaments": {}}

    with tempfile.TemporaryDirectory() as tmpdir:
        cfile = os.path.join(tmpdir, "lastconf.conf")
        with mock.patch.object(config_gui, "config_file", return_value=cfile), \
             mock.patch.object(config_gui, "form", form), \
             mock.patch.object(config_gui, "configs", configs), \
             mock.patch.object(config_gui.conf, "writeconfig", side_effect=lambda _k, n, s: written.setdefault(n, dict(s))):
            cfg = config_gui.get_config()
            assert cfg["linearping"] == "350"
            config_gui.on_config()

    assert ";P2PP WIPEFEEDRATE=200" in written["P2PP - SideWipe -MyPrinter"]["start_gcode"]
    assert ";P2PP AUTOADDPURGE" not in written["P2PP - SideWipe -MyPrinter"]["start_gcode"]
    assert ";P2PP BIGBRAIN3D_FAN_OFF_PAUSE = 250" in written["P2PP - BB3D -MyPrinter"]["start_gcode"]
    assert "BIGBRAIN3D_FAN_OFF_DELAY" not in written["P2PP - BB3D -MyPrinter"]["start_gcode"]
    assert ";P2PP AUTOADDPURGE" in written["P2PP - FullPurge -MyPrinter"]["start_gcode"]
    assert ";P2PP ACCESSORYMODE_MAF" in written["P2PP - P2 AccMode -MyPrinter"]["start_gcode"]
    assert "; ;P2PP" not in written["P2PP - P2 AccMode -MyPrinter"]["start_gcode"]


def test_invalid_printer_profile_aborts_without_writing():
    form = _make_fake_form(printerprofile="bad", linearping="350")
    form.backup = types.SimpleNamespace(isChecked=lambda: True)
    form.toolBox = mock.MagicMock()
    form.log = mock.MagicMock()
    configs = {"printers": {"MyPrinter": {"start_gcode": "G28", "retract_before_travel": "1,1,1,1"}}, "prints": {}, "filaments": {}}
    with tempfile.TemporaryDirectory() as tmpdir:
        cfile = os.path.join(tmpdir, "lastconf.conf")
        with mock.patch.object(config_gui, "config_file", return_value=cfile), \
             mock.patch.object(config_gui, "form", form), \
             mock.patch.object(config_gui, "configs", configs), \
             mock.patch.object(config_gui.conf, "writeconfig") as mock_write:
            config_gui.on_config()
            mock_write.assert_not_called()


if __name__ == "__main__":
    test_linearping_directive_emits_and_removes_correct_spelling()
    test_config_gui_sibling_emitter_and_validation_fixes()
    test_invalid_printer_profile_aborts_without_writing()
    print("PASS: config_gui emitter and validation tests")
