"""Unit tests for OS config paths without PyQt5 (AUD-003)."""

import hashlib
import os
import sys
import tempfile
import types
import unittest.mock as mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _import_config_modules():
    """Import config_gui and prusaconfig using lightweight Qt stubs."""
    qt = types.ModuleType("PyQt5")
    qt.uic = types.SimpleNamespace(loadUiType=lambda *_: (object, object))
    qt_widgets = types.ModuleType("PyQt5.QtWidgets")
    qt_widgets.QApplication = object
    qt_widgets.QPushButton = object
    qt_widgets.QComboBox = object
    qt_widgets.QStyledItemDelegate = object
    qt_core = types.ModuleType("PyQt5.QtCore")
    qt_core.QEvent = object
    qt_core.Qt = object
    qt_gui = types.ModuleType("PyQt5.QtGui")
    qt_gui.QStandardItem = object
    qt_gui.QFontMetrics = object
    image_rc = types.ModuleType("image_rc")

    stubs = {
        "PyQt5": qt,
        "PyQt5.QtWidgets": qt_widgets,
        "PyQt5.QtCore": qt_core,
        "PyQt5.QtGui": qt_gui,
        "image_rc": image_rc,
    }
    saved = {k: sys.modules.get(k) for k in stubs}
    try:
        sys.modules.update(stubs)
        import config.config_gui as config_gui
        import config.prusaconfig as prusaconfig
        return config_gui, prusaconfig
    finally:
        for k, prev in saved.items():
            if prev is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = prev


config_gui, prusaconfig = _import_config_modules()


def test_config_file_never_targets_ui_asset():
    ui_path = os.path.join(ROOT, "p2ppconf.ui")
    before = hashlib.sha256(open(ui_path, "rb").read()).hexdigest()
    for plat in ("win32", "linux", "darwin"):
        with mock.patch.object(sys, "platform", plat), mock.patch.object(
            sys, "argv", [os.path.join(ROOT, "P2PP.py"), "-config"]
        ):
            path = config_gui.config_file()
            assert not path.endswith(".ui"), f"config_file targeted UI file on {plat}: {path}"
            assert os.path.basename(path) == "lastconf.conf"
    after = hashlib.sha256(open(ui_path, "rb").read()).hexdigest()
    assert before == after


def test_os_specific_config_dirs():
    assert "AppData" in config_gui.config_dir("win32", {}, "C:/Users/me")
    assert "Library" in config_gui.config_dir("darwin", {}, "/Users/me")
    assert config_gui.config_dir("linux", {"XDG_CONFIG_HOME": "/xdg"}, "/home/me").startswith("/xdg")
    assert config_gui.config_dir("linux", {}, "/home/me").endswith(os.path.join(".config", "p2pp"))


def test_prusaconfig_folder_and_missing_dir():
    assert prusaconfig.folder("printer", "darwin", {}, "/Users/me").endswith(
        os.path.join("Application Support", "PrusaSlicer", "printer")
    )
    assert prusaconfig.folder("printer", "win32", {"APPDATA": "C:/AppData"}, "C:/Users/me").endswith(
        os.path.join("PrusaSlicer", "printer")
    )
    linux_path = prusaconfig.folder("printer", "linux", {"XDG_CONFIG_HOME": "/xdg"}, "/home/me")
    assert linux_path.endswith(os.path.join("PrusaSlicer", "printer"))
    with tempfile.TemporaryDirectory() as tmpdir:
        missing = os.path.join(tmpdir, "does-not-exist")
        with mock.patch.object(prusaconfig, "folder", return_value=missing):
            assert prusaconfig.get_configs("printer") == []


class _Widget:
    def __init__(self, text="", checked=False):
        self._text = text
        self._checked = checked

    def text(self):
        return self._text

    def setText(self, val):
        self._text = val

    def toPlainText(self):
        return self._text

    def isChecked(self):
        return self._checked

    def setChecked(self, val):
        self._checked = val

    def currentText(self):
        return self._text

    def currentData(self):
        return []


def _make_fake_form(printerprofile="0" * 16, linearping="400"):
    form = types.SimpleNamespace(statusBar=mock.MagicMock())
    for name in (
        "printerprofile", "spliceoffset", "extrafilament", "linearping", "materials",
        "sw_xloc", "sw_miny", "sw_maxy", "sw_wipeFeedrate", "bb3d_blobsize",
        "bb3d_coolingtime", "bb3d_locx", "bb3d_motorlow", "bb3d_motorhigh",
        "bb3d_fanoffdelay", "bb3d_primingblobs", "bb3d_whacks", "maxdelta",
        "fp_wipefeedrate", "pplusppm", "pplus_loading", "printerlist", "printlist",
        "filamentlist",
    ):
        setattr(form, name, _Widget(""))
    for name in (
        "consolewait", "saveunprocessed", "absoluteextruder", "convertfilename",
        "linearping_enable", "sidewipe_enable", "sidewipe_autoadd", "bb_enable",
        "bb3d_autoadd", "bb3d_left", "towerdelta", "fullpurge_enable", "fp_autoadd",
        "accmode_p2", "accmode_pplus",
    ):
        setattr(form, name, _Widget(checked=False))
    form.printerlist = _Widget("MyPrinter")
    form.printerprofile = _Widget(printerprofile)
    form.linearping = _Widget(linearping)
    form.materials = _Widget(";P2PP MATERIAL_DEFAULT_0_0_0")
    return form


def test_save_and_load_roundtrip_without_touching_ui():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfile = os.path.join(tmpdir, "nested", "lastconf.conf")
        fake_form = _make_fake_form()
        with mock.patch.object(config_gui, "config_file", return_value=cfile), mock.patch.object(
            config_gui, "form", fake_form
        ):
            cfg = config_gui.get_config()
            assert os.path.isfile(cfile)
            assert cfg["printerprofile"] == "0" * 16
            fake_form.printerprofile.setText("")
            config_gui.set_config()
            assert fake_form.printerprofile.text() == "0" * 16


def test_omega_inspect_supports_16_and_32_char_ids_and_mcfx():
    """omega_inspect extracts 16-char P2, 32-char P3 O22, and .mcfx meta.json IDs (AUD-042)."""
    import json
    import zipfile

    fake_form = _make_fake_form(printerprofile="")
    fake_form.log = mock.MagicMock()

    p2_id = "0123456789ABCDEF"
    p3_id = "0123456789ABCDEF0123456789ABCDEF"

    with tempfile.TemporaryDirectory() as tmpdir, mock.patch.object(config_gui, "form", fake_form):
        p2_file = os.path.join(tmpdir, "p2.gcode")
        with open(p2_file, "w", encoding="utf-8") as fh:
            fh.write(f"O21 D0014\nO22 D{p2_id.lower()}\n")
        prusaconfig.omega_inspect(p2_file)
        assert fake_form.printerprofile.text() == p2_id

        p3_gcode = os.path.join(tmpdir, "p3.gcode")
        with open(p3_gcode, "w", encoding="utf-8") as fh:
            fh.write(f"O22 D{p3_id.lower()}\n")
        prusaconfig.omega_inspect(p3_gcode)
        assert fake_form.printerprofile.text() == p3_id

        mcfx_file = os.path.join(tmpdir, "job.mcfx")
        with zipfile.ZipFile(mcfx_file, "w") as zf:
            zf.writestr("meta.json", json.dumps({"printerProfile": {"id": p3_id.lower()}}))
        fake_form.printerprofile.setText("")
        prusaconfig.omega_inspect(mcfx_file)
        assert fake_form.printerprofile.text() == p3_id


if __name__ == "__main__":
    test_config_file_never_targets_ui_asset()
    test_os_specific_config_dirs()
    test_prusaconfig_folder_and_missing_dir()
    test_save_and_load_roundtrip_without_touching_ui()
    test_omega_inspect_supports_16_and_32_char_ids_and_mcfx()
    print("PASS: config path tests")
