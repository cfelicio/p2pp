__author__ = 'Tom Van den Eede'
__copyright__ = 'Copyright 2018-2022, Palette2 Splicer Post Processing Project'
__credits__ = ['Tom Van den Eede']
__license__ = 'GPLv3 '
__maintainer__ = 'Tom Van den Eede'
__email__ = 'P2PP@pandora.be'

from PyQt5 import uic
from PyQt5.QtWidgets import QApplication
# following imports are needed to run the program.  DO NOT REMOVE
import image_rc
import config.qdroptarget
import config.qmulticombo
import config.prusaconfig as conf
import p2pp.uifiles as uifiles
import sys
import os
import copy
import json
import traceback
from typing import Any

form: Any = None

configs: dict[str, dict[str, Any]] = {
    "printers": {},
    "prints": {},
    "filaments": {},
}

_TEXT_FIELDS: tuple[tuple[str, str], ...] = (
    ("printerprofile", "printerprofile"),
    ("spliceoffset", "spliceoffset"),
    ("extrafilament", "extrafilament"),
    ("linearping", "linearping"),
    ("sw_xloc", "sw_xloc"),
    ("sw_miny", "sw_miny"),
    ("sw_maxy", "sw_maxy"),
    ("sw_wiperate", "sw_wipeFeedrate"),
    ("bb_blobsize", "bb3d_blobsize"),
    ("bb_cooling", "bb3d_coolingtime"),
    ("bb_xloc", "bb3d_locx"),
    ("bb_motormax", "bb3d_motorhigh"),
    ("bb_motormin", "bb3d_motorlow"),
    ("bb_fandelay", "bb3d_fanoffdelay"),
    ("bb_priming", "bb3d_primingblobs"),
    ("bb_whacks", "bb3d_whacks"),
    ("tower_maxdelta", "maxdelta"),
    ("fp_wiperate", "fp_wipefeedrate"),
    ("accmode_ppm", "pplusppm"),
    ("accmode_lo", "pplus_loading"),
)

_CHECK_FIELDS: tuple[tuple[str, str], ...] = (
    ("consolewait", "consolewait"),
    ("saveunprocessed", "saveunprocessed"),
    ("absoluteextrusion", "absoluteextruder"),
    ("addmcf", "convertfilename"),
    ("linearpingenable", "linearping_enable"),
    ("sw_enable", "sidewipe_enable"),
    ("sw_autoadd", "sidewipe_autoadd"),
    ("bb_enable", "bb_enable"),
    ("bb_autoadd", "bb3d_autoadd"),
    ("bb_left", "bb3d_left"),
    ("tower_enable", "towerdelta"),
    ("fp_enable", "fullpurge_enable"),
    ("fp_autoadd", "fp_autoadd"),
    ("accmode_p2", "accmode_p2"),
    ("accmode_pplus", "accmode_pplus"),
)

_PRINTER_PREFIXES: tuple[str, ...] = (
    "P2PP - Basic -",
    "P2PP - SideWipe -",
    "P2PP - BB3D -",
    "P2PP - TowerDelta -",
    "P2PP - FullPurge -",
    "P2PP - P2 AccMode -",
    "P2PP - PPlus AccMode -",
)


def on_click():
    sys.exit(0)


def create_logitem(text, color="#000000"):
    word = '<span style=\" color: {}\">  {}</span>'.format(color, text)
    form.log.append(word)


def config_dir(platform_name=None, environ=None, home=None):
    platform_name = sys.platform if platform_name is None else platform_name
    environ = os.environ if environ is None else environ
    home = os.path.expanduser("~") if home is None else home
    if platform_name == "darwin":
        return os.path.join(home, "Library", "Application Support", "P2PP")
    if platform_name == "win32":
        base = environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
        return os.path.join(base, "P2PP")
    xdg = environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return os.path.join(xdg, "p2pp")


def config_file():
    return os.path.join(config_dir(), "lastconf.conf")


def set_config():
    try:
        with open(config_file(), "r") as f:
            cfg = json.load(f)
    except (ValueError, OSError):
        return

    for key, widget_attr in _TEXT_FIELDS:
        if key in cfg:
            getattr(form, widget_attr).setText(cfg[key])

    for key, widget_attr in _CHECK_FIELDS:
        if key in cfg:
            getattr(form, widget_attr).setChecked(cfg[key])

    if "materials" in cfg:
        form.materials.setText(cfg["materials"].replace("\\n", "\n"))

    form.statusBar.showMessage("Retrieved previous configuration")


def get_config():
    cfg: dict[str, Any] = {
        "printers": [form.printerlist.currentText()],
        "prints": form.printlist.currentData(),
        "filaments": form.filamentlist.currentData(),
        "materials": form.materials.toPlainText().replace("\n", "\\n"),
    }
    for key, widget_attr in _TEXT_FIELDS:
        cfg[key] = getattr(form, widget_attr).text()
    for key, widget_attr in _CHECK_FIELDS:
        cfg[key] = getattr(form, widget_attr).isChecked()

    if cfg["printers"] is None or cfg["printers"] == "":
        cfg["printers"] = []

    if cfg["prints"] is None:
        cfg["prints"] = []

    if cfg["filaments"] is None:
        cfg["filaments"] = []

    try:
        if float(cfg["linearping"]) < 350:
            cfg["linearping"] = "350"
    except (ValueError, TypeError):
        cfg["linearping"] = "350"

    try:
        cfile = config_file()
        parent = os.path.dirname(cfile)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(cfile, "w", encoding="utf-8") as f:
            json.dump(cfg, f)
    except OSError:
        pass

    return cfg


def remove_p2ppconfig(store):
    removeditems = [
        ";P2PP PRINTERPROFILE",
        ";P2PP SPLICEOFFSET",
        ";P2PP EXTRAENDFILAMENT",
        ";P2PP MATERIAL_DEFAULT",
        ";P2PP LINEARPINGLENGTH",
        ";P2PP CONSOLEWAIT",
        ";P2PP SAVEUNPROCESSED",
        ";P2PP SIDEWIPE",
        ";P2PP WIPEFEEDRATE",
        ";P2PP AUTOADDPURGE",
        ";P2PP BIGBRAIN3D",
        ";P2PP PURGETOWERDELTA",
        ";P2PP FULLPURGEREDUCTION",
        ";P2PP ACCESSORYMODE",
        ";P2PP P+PPM",
        ";P2PP P+LOADINGOFFSET",
    ]
    try:
        gcodelines = store["start_gcode"].split("\\n")
        result = []
        for line in gcodelines:
            removed = line.startswith(";P2PP") and any(rlin in line for rlin in removeditems)
            if not removed:
                result.append(line)
            else:
                create_logitem("Previous config line removed: {}".format(line), "blue")
        store["start_gcode"] = "\\n".join(result)
    except KeyError:
        pass


def _build_gcode_blocks(cfg):
    layergcode = [
        ";LAYER [layer_num]",
        ";LAYERHEIGHT [layer_z]",
    ]

    basiccode = [
        ";P2PP PRINTERPROFILE={}".format(cfg["printerprofile"]),
        ";P2PP SPLICEOFFSET={}".format(cfg["spliceoffset"]),
        ";P2PP EXTRAENDFILAMENT={}".format(cfg["extrafilament"]),
        cfg["materials"],
    ]
    if cfg["linearpingenable"]:
        basiccode.append(";P2PP LINEARPINGLENGTH={}".format(cfg["linearping"]))
    if cfg["consolewait"]:
        basiccode.append(";P2PP CONSOLEWAIT")
    if cfg["saveunprocessed"]:
        basiccode.append(";P2PP SAVEUNPROCESSED")
    if cfg["absoluteextrusion"]:
        basiccode.append(";P2PP ABSOLUTEEXTRUDER")

    if cfg["sw_maxy"] == cfg["sw_miny"]:
        cfg["sw_wiperate"] = "200"

    swcode = [
        ";P2PP SIDEWIPELOC=X{}".format(cfg["sw_xloc"]),
        ";P2PP SIDEWIPEMINY={}".format(cfg["sw_miny"]),
        ";P2PP SIDEWIPEMAXY={}".format(cfg["sw_maxy"]),
        ";P2PP WIPEFEEDRATE={}".format(cfg["sw_wiperate"]),
    ]
    if cfg["sw_autoadd"]:
        swcode.append(";P2PP AUTOADDPURGE")

    bbcode = [
        ";P2PP BIGBRAIN3D_BLOBSIZE = {}".format(cfg["bb_blobsize"]),
        ";P2PP BIGBRAIN3D_COOLINGTIME = {}".format(cfg["bb_cooling"]),
        ";P2PP BIGBRAIN3D_PURGEPOSITION = {}".format(cfg["bb_xloc"]),
        ";P2PP BIGBRAIN3D_MOTORPOWER_HIGH = {}".format(cfg["bb_motormax"]),
        ";P2PP BIGBRAIN3D_MOTORPOWER_NORMAL = {}".format(cfg["bb_motormin"]),
        ";P2PP BIGBRAIN3D_FAN_OFF_PAUSE = {}".format(cfg["bb_fandelay"]),
        ";P2PP BIGBRAIN3D_ENABLE",
        ";P2PP BIGBRAIN3D_PRIME_BLOBS = {}".format(cfg["bb_priming"]),
        ";P2PP BIGBRAIN3D_NUMBER_OF_WHACKS = {}".format(cfg["bb_whacks"]),
    ]
    if cfg["bb_left"]:
        bbcode.append(";P2PP BIGBRAIN3D_LEFT_SIDE")
    if cfg["bb_autoadd"]:
        bbcode.append(";P2PP AUTOADDPURGE")

    twcode = [";P2PP PURGETOWERDELTA={}".format(cfg["tower_maxdelta"])]

    fpcode = [
        ";P2PP FULLPURGEREDUCTION",
        ";P2PP WIPEFEEDRATE={}".format(cfg["fp_wiperate"]),
    ]
    if cfg["fp_autoadd"]:
        fpcode.append(";P2PP AUTOADDPURGE")

    return layergcode, basiccode, swcode, bbcode, twcode, fpcode


def _strip_p2pp_printer_prefix(name):
    if name.startswith("P2PP"):
        for prefix in _PRINTER_PREFIXES:
            name = name.replace(prefix, "")
    return name


def _apply_printer_configs(cfg, blocks):
    layergcode, basiccode, swcode, bbcode, twcode, fpcode = blocks
    updated_printers = 0

    for name in cfg["printers"]:
        name = name.strip()
        if not name:
            continue
        updated_printers += 1
        create_logitem("Generating config based on pinrter profile {} ".format(name), "blue")

        store = copy.deepcopy(configs["printers"][name])
        remove_p2ppconfig(store)

        store["layer_gcode"] = "\\n".join(layergcode)
        store["single_extruder_multi_material"] = 1
        store["use_relative_e_distances"] = 1
        store["binary_gcode"] = 0

        extra_end = "; EXTRA_CONFIG_VARIABLES\\n; wipe_tower_x = {wipe_tower_x}\\n; wipe_tower_y = {wipe_tower_y}"
        existing_end = store.get("end_gcode", "")
        if "; EXTRA_CONFIG_VARIABLES" not in existing_end:
            store["end_gcode"] = (existing_end + "\\n" + extra_end) if existing_end else extra_end

        if len(store["retract_before_travel"].split(",")) == 1:
            for item in conf.printer_extend_parameters_comma:
                if item in store:
                    store[item] = ",".join([store[item]] * 4)
            for item in conf.printer_extend_parameters_semicolon:
                if item in store:
                    store[item] = ";".join([store[item]] * 4)

        store["start_gcode"] += "\\n" + "\\n".join(basiccode)
        basic_startcode = store["start_gcode"]
        base_name = _strip_p2pp_printer_prefix(name)

        create_logitem("--> BASIC CONFIG")
        conf.writeconfig("printer", "P2PP - Basic -" + base_name, store)

        variants = (
            ("sw_enable", "--> SideWipe CONFIG", "P2PP - SideWipe -", "\\n".join(swcode)),
            ("bb_enable", "--> BigBrain 3D CONFIG", "P2PP - BB3D -", "\\n".join(bbcode)),
            ("tower_enable", "--> Tower Delta CONFIG", "P2PP - TowerDelta -", "\\n".join(twcode)),
            ("fp_enable", "--> Full Purge Reduction CONFIG", "P2PP - FullPurge -", "\\n".join(fpcode)),
            ("accmode_p2", "--> P2PP Accessory Mode Config", "P2PP - P2 AccMode -", ";P2PP ACCESSORYMODE_MAF"),
        )
        for flag_key, log_msg, prefix, extra_code in variants:
            if cfg[flag_key]:
                create_logitem(log_msg)
                store["start_gcode"] = basic_startcode + "\\n" + extra_code
                conf.writeconfig("printer", prefix + base_name, store)

        if cfg["accmode_pplus"]:
            create_logitem("--> P2PP Accessory Mode Config")
            store["start_gcode"] = (
                basic_startcode
                + "\\n;P2PP ACCESSORYMODE_MSF"
                + "\\n;P2PP P+PPM={}".format(cfg["accmode_ppm"])
                + "\\n;P2PP P+LOADINGOFFSET={}".format(cfg["accmode_lo"])
            )
            store["extra_loading_move"] = 0
            store["cooling_tube_length"] = 0
            store["cooling_tube_retraction"] = 0
            store["parking_pos_retraction"] = 0
            conf.writeconfig("printer", "P2PP - PPlus AccMode -" + base_name, store)

    return updated_printers


def _apply_print_configs(cfg):
    updated_prints = 0
    for name in cfg["prints"]:
        name = name.strip()
        updated_prints += 1
        create_logitem("Generating config based on print profile {}".format(name))
        store_prt = copy.deepcopy(configs["prints"][name])

        if cfg["addmcf"]:
            out_fmt = store_prt.get("output_filename_format", "[input_filename_base].gcode")
            if ".mcf." not in out_fmt:
                store_prt["output_filename_format"] = out_fmt.replace(".gcode", ".mcf.gcode")
        store_prt["post_process"] = conf.scriptname()
        store_prt["single_extruder_multi_material_priming"] = "0"
        store_prt["min_skirt_length"] = "0"
        store_prt["skirts"] = "0"
        store_prt["compatible_printers_condition"] = ""
        conf.writeconfig("print", "P2PP - " + name, store_prt)
    return updated_prints


def _apply_filament_configs(cfg):
    updated_filaments = 0
    for name in cfg["filaments"]:
        name = name.strip()
        updated_filaments += 1
        create_logitem("Generating config based on  filament profile {}".format(name))
        store = copy.deepcopy(configs["filaments"][name])
        store["compatible_printers_condition"] = ""
        store["filament_ramming_parameters"] = (
            "10 10| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 "
            "2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6"
        )
        store["filament_minimal_purge_on_wipe_tower"] = 0
        store["filament_cooling_final_speed"] = 0
        store["filament_cooling_initial_speed"] = 0
        store["filament_cooling_moves"] = 0
        store["filament_toolchange_delay"] = 0
        store["filament_unload_time"] = 0
        store["filament_unloading_speed"] = 0
        store["filament_unloading_speed_start"] = 0
        store["filament_loading_speed"] = 0
        store["filament_loading_speed_start"] = 0
        conf.writeconfig("filament", "P2PP - " + name, store)
    return updated_filaments


def on_config():
    try:
        create_logitem("Processing started...")
        form.statusBar.showMessage("Processing...")
        if not form.backup.isChecked():
            create_logitem("  Make a backup of your current setup before starting", "red")
            create_logitem("  Processing ENDED", "red")
            form.statusBar.showMessage("Processing Error occurred - Backup not confirmed")
            form.toolBox.setCurrentIndex(7)
            return

        cfg = get_config()

        create_logitem("Checking supplied information...")

        if cfg["printers"] == [] and cfg["prints"] == [] and cfg["filaments"] == []:
            create_logitem("  Chose at least a printer,  print or filament profile", "red")
            create_logitem("  Processing ENDED", "red")
            form.statusBar.showMessage("Processing Error occurred - No item selected")
            form.toolBox.setCurrentIndex(7)
            return

        profile_id = cfg["printerprofile"].strip()
        if len(profile_id) not in (16, 32) or not all(ch in "0123456789ABCDEFabcdef" for ch in profile_id):
            create_logitem("  Invalid printer profile ID (expected 16-char P2 or 32-char P3 hex ID)", "red")
            form.statusBar.showMessage("Processing Error occurred - Invalid printer profile ID")
            form.toolBox.setCurrentIndex(7)
            return

        blocks = _build_gcode_blocks(cfg)
        updated_printers = _apply_printer_configs(cfg, blocks)
        updated_prints = _apply_print_configs(cfg)
        updated_filaments = _apply_filament_configs(cfg)

        create_logitem(
            "Updated {} printer, {} print and {} filament profiles".format(
                updated_printers, updated_prints, updated_filaments
            )
        )
        form.statusBar.showMessage("Processing Completed, see log panel for info")

    except Exception as e:
        create_logitem("We're sorry but an unexpected error occurred while processing your file", "red")
        create_logitem("Please submit an issue report on https://github.com/cfelicio/p2pp/issues", "red")
        create_logitem(" ")
        create_logitem("<b>Error:</b> {}".format(e))
        tb = traceback.format_tb(e.__traceback__)
        create_logitem(" ")
        create_logitem("<b>Traceback Info:</b>")
        for line in tb:
            create_logitem("{}".format(line))


def populate_dropdowns():
    global form, configs

    check = form.includeDefault.isChecked()
    for category, widget in (
        ("printers", form.printerlist),
        ("prints", form.printlist),
        ("filaments", form.filamentlist),
    ):
        widget.clear()
        for entry in configs[category].keys():
            if check or not entry.startswith("(default) -"):
                widget.addItem(entry)
        widget.setCurrentIndex(-1)


def init_gui():
    global form, configs

    Form, Window = uic.loadUiType(uifiles.find_ui("p2ppconf.ui"))
    app = QApplication([])
    window = Window()
    form = Form()
    form.setupUi(window)

    for p in conf.get_configs("printer"):
        if not p.endswith(".ini"):
            continue
        tmpStore: dict[str, Any] = {}
        conf.loadconfig("printer", p, tmpStore)
        name = p[:-4]
        configs["printers"][name] = tmpStore
        form.printerlist.addItem(name)

    for prt in conf.get_configs("print"):
        if not prt.endswith(".ini"):
            continue
        tmpStore = {}
        conf.loadconfig("print", prt, tmpStore)
        name = prt[:-4]
        form.printlist.addItem(name)
        configs["prints"][name] = tmpStore

    for fil in conf.get_configs("filament"):
        if not fil.endswith(".ini"):
            continue
        tmpStore = {}
        conf.loadconfig("filament", fil, tmpStore)
        # filter for 1.75mm filaments only  1.65 -- 1.85
        try:
            if abs(float(tmpStore["filament_diameter"]) - 1.75) < 0.10:
                name = fil[:-4]
                form.filamentlist.addItem(name)
                configs["filaments"][name] = tmpStore
        except (KeyError, ValueError, TypeError):
            pass

    conf.load_default_configs()
    conf.add_config(configs)
    populate_dropdowns()
    set_config()
    form.includeDefault.stateChanged.connect(populate_dropdowns)
    form.exitButton.clicked.connect(on_click)
    form.applyConfig.clicked.connect(on_config)
    form.toolBox.setCurrentIndex(0)
    form.printerlist.setCurrentIndex(-1)
    window.show()
    get_config()
    app.exec()
