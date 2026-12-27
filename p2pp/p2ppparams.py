__author__ = 'Tom Van den Eede'
__copyright__ = 'Copyright 2018-2022, Palette2 Splicer Post Processing Project'
__credits__ = ['Tom Van den Eede',
               'Tim Brookman'
               ]
__license__ = 'GPLv3'
__maintainer__ = 'Tom Van den Eede'
__email__ = 'P2PP@pandora.be'

from typing import Any, Callable
import p2pp.gui as gui
import p2pp.variables as v
from packaging import version as semver_version

# SECTION Helper functions


def floatparameter(s):
    try:
        return float(s)
    except ValueError:
        return 0


def intparameter(s):
    try:
        return int(s)
    except ValueError:
        return 0


# SECTION Directive handlers

def _handle_printerprofile(value):
    value = value.strip(" ")
    id_len = 32 if v.palette3 else 16

    if len(value) != id_len:
        gui.log_warning("Invalid Printer profile!  - Has invalid length (expect {}) - [{}]"
                        .format(id_len, value))
        value = ""

    if not all(char in set("0123456789ABCDEFabcdef") for char in value):
        gui.log_warning("Invalid Printer profile!  - Invalid characters  (expect 0123456789abcdef) - [{}]"
                        .format(value))
        value = ""

    if len(value) <= id_len:
        v.printer_profile_string = value


def _handle_palette3(colors, include_profile_in_warning):
    def _handler(_value):
        if len(v.printer_profile_string) == 16:
            if include_profile_in_warning:
                gui.log_warning(
                    "Invalid Printer profile!  - P3 printer profile should be 32 characters ({})"
                    .format(v.printer_profile_string)
                )
            else:
                gui.log_warning("Invalid Printer profile!  - P3 printer profile should be 32 characters")

        v.palette3 = True
        v.colors = colors
        v.min_start_splice_length = max(v.min_start_splice_length, v.min_first_splice_p3)
        v.min_splice_length = max(v.min_splice_length, v.min_splice_p3)
    return _handler


def _handle_p3_hostname(value):
    hostname = v.validate_p3_hostname(value)
    if hostname is None:
        gui.log_warning(
            "Invalid P3_HOSTNAME [{}] - only characters a-z A-Z 0-9 . _ - are allowed (max {} chars). Ignoring value."
            .format(value, v.P3_HOSTNAME_MAX_LENGTH)
        )
    else:
        v.p3_hostname = hostname


def _handle_accessorymode_mafx(_value):
    if not v.palette3:
        gui.log_warning("ACCESSORYMODE_MAFX can only be used with Palette 3!")
        gui.log_warning("This file may not print correctly")
    v.accessory_mode = True
    gui.create_logitem("Config: Palette3 Accessory Mode Selected")


def _handle_accessorymode_maf(_value):
    if v.palette3:
        gui.log_warning("For Palette3 use ACCESSORYMODE_MAFX instead of ACCESSORYMODE_MAF")
        gui.log_warning("This file may not print correctly")
    v.accessory_mode = True
    v.colors = 4
    gui.create_logitem("Config: Palette2 Accessory Mode Selected")


def _handle_accessorymode_msf(_value):
    if v.palette3:
        gui.log_warning("For Palette3 use ACCESSORYMODE_MAFX instead of ACCESSORYMODE_MSF")
        gui.log_warning("This file may not print correctly")
    v.accessory_mode = True
    v.palette_plus = True
    v.colors = 4
    gui.create_logitem("Config: Palette+ Accessory Mode Selected")


def _handle_purgespeedadjust(value):
    v.purgespeedmultiplier = floatparameter(value) / 100.0
    v.purgespeedmultiplier = min(max(v.purgespeedmultiplier, 0.1), 5.0)


def _handle_minstartsplice(value):
    v.min_start_splice_length = floatparameter(value)
    if v.palette3 and v.min_start_splice_length < v.min_first_splice_p3:
        gui.log_warning("Minimal first slice length adjusted to {}mm for palette 3".format(v.min_first_splice_p3))
        v.min_start_splice_length = v.min_first_splice_p3
    if v.min_start_splice_length < 100:
        v.min_start_splice_length = 100
        gui.log_warning("Minimal first slice length adjusted to 100mm")


def _handle_minsplice(value):
    v.min_splice_length = floatparameter(value)
    if v.palette3 and v.min_splice_length < v.min_splice_p3:
        gui.log_warning("Minimal slice length adjusted to {}mm for palette 3".format(v.min_splice_p3))
        v.min_splice_length = v.min_splice_p3
    if v.min_splice_length < 70:
        v.min_splice_length = 70
        gui.log_warning("Minimal slice length adjusted to 70mm")


def _handle_bigbrain3d_enable(_value):
    if not v.wipe_remove_sparse_layers:
        v.bigbrain3d_purge_enabled = True
        gui.create_logitem("<b>BIGBRAIN3D Will only work with installed hardware on a Prusa Printer</b>")
    else:
        gui.log_warning("<b>BIGBRAIN3D mode not compatible with sparse wipe tower in PS</b>")


def _handle_blobster_enable(_value):
    if not v.wipe_remove_sparse_layers:
        v.blobster_purge_enabled = True
        v.mechpurge_blob_size = 180
        v.mechpurge_minimalclearenceheight = 30
        v.mechpurge_blob_cooling_time = 60
        gui.create_logitem("<b>BLOBSTER Will only work with installed hardware on a Prusa Printer</b>")
    else:
        gui.log_warning("<b>BLOBSTER mode not compatible with sparse wipe tower in PS</b>")


def _parse_int_list(value, attr, warning_msg, transform=abs):
    target: list[int] = []
    for item in value.split(","):
        try:
            target.append(transform(int(item)))
        except ValueError:
            gui.log_warning(warning_msg)
    setattr(v, attr, target)


def _handle_blobster_advanced_length(value):
    _parse_int_list(
        value,
        "blobster_advanced_length",
        "BLOBSTER_ADVANCED_LENGTH parameter accepts a list of interger values (length in mm)",
    )


def _handle_blobster_advanced_speed(value):
    _parse_int_list(
        value,
        "blobster_advanced_speed",
        "BLOBSTER_ADVANCED_SPEEDH parameter accepts a list of interger values (length in mm)",
    )


def _handle_blobster_advanced_fan(value):
    _parse_int_list(
        value,
        "blobster_advanced_fan",
        "BLOBSTER_ADVANCED_FAN parameter accepts a list of interger values (percentage 0-100)",
        transform=lambda n: int(min(abs(n), 100) * 2.55),
    )


def _handle_mapphysicalextruder(value):
    try:
        fields = value.split(",")
        v.mapphysical = True
        v.mapphysicalfrom = int(floatparameter(fields[0]))
        v.mapphysicalto = int(floatparameter(fields[1]))
    except (IndexError, ValueError):
        gui.log_warning("MAPPHYSICALEXTRUDER - ERROR in parameters {}, should be source,target".format(value))
        v.mapphysical = False


def _handle_linearpinglength(value):
    v.ping_interval = floatparameter(value)
    v.ping_length_multiplier = 1.0
    if not v.powerchaos:
        if v.ping_interval < 100:
            v.ping_interval = 100
            gui.log_warning("Minimal Linear Ping distance is 300mm!  Your config stated: {}".format(value))
        gui.create_logitem("Linear Ping interval of  {:-6.2f}mm".format(v.ping_interval))


def _handle_purgetopspeed(value):
    v.purgetopspeed = int(floatparameter(value))
    if v.purgetopspeed < 200:
        v.purgetopspeed = v.purgetopspeed * 60
    gui.create_logitem("Purge Max speed set to {:.0f}mm/min ({}mm/s)".format(v.purgetopspeed, v.purgetopspeed / 60))


def _handle_sidewipecorrection(value):
    v.sidewipe_correction = floatparameter(value)
    if v.sidewipe_correction < 0.9 or v.sidewipe_correction > 1.10:
        v.sidewipe_correction = 1.0


def _handle_purgetowerdelta(value):
    parm = abs(floatparameter(value))
    if parm > 0.001 and v.wipe_remove_sparse_layers:
        gui.log_warning("TOWER DELTA feature mode not compatible with sparse wipe tower in PS")
        v.max_tower_z_delta = 0.0
    elif parm != 0.0:
        v.max_tower_z_delta = parm
        gui.create_logitem("Max Purge Tower Delta set to {:-2.2f}mm".format(v.max_tower_z_delta))


def _handle_fullpurgereduction(_value):
    if not v.wipe_remove_sparse_layers:
        gui.create_logitem("Full purge reduction configured")
        v.full_purge_reduction = True
        v.needpurgetower = True
    else:
        gui.log_warning("FULL PURGE TOWER REDUCTION feature mode not compatible with sparse wipe tower in PS")
        v.full_purge_reduction = False


def _handle_checkversion(_value):
    import p2pp.checkversion as cv
    import version
    latest = cv.get_version(cv.MASTER)
    if latest:
        if semver_version.parse(latest) > semver_version.parse(version.Version):
            gui.create_logitem("New version of P2PP available ({})".format(latest), "red", False, "2.0")


def _handle_finish_moves_m400(_value):
    v.finish_moves = "M400"
    v.replace_G4P0 = True


def _set_flag(attr, const_value=True, log_msg=None):
    def _handler(_value):
        setattr(v, attr, const_value)
        if log_msg is not None:
            gui.create_logitem(log_msg)
    return _handler


def _set_value(attr, parser: Callable[[str], Any], log_fmt=None):
    def _handler(value):
        parsed = parser(value)
        setattr(v, attr, parsed)
        if log_fmt is not None:
            gui.create_logitem(log_fmt.format(parsed))
    return _handler


def _append_value(attr):
    def _handler(value):
        getattr(v, attr).append(value)
    return _handler


_DIRECTIVE_HANDLERS: dict[str, Callable[[str], None]] = {
    "TEMPERATURECONTROL": _set_flag("process_temp"),
    "SAVEUNPROCESSED": _set_flag("save_unprocessed"),
    "P3_PROCESSPREHEAT": _set_flag("p3_process_preheat"),
    "P3_ROTATEINTERFACE": _set_flag("p3_upside_down"),
    "PRINTERPROFILE": _handle_printerprofile,
    "PALETTE3": _handle_palette3(4, include_profile_in_warning=True),
    "PALETTE3_PRO": _handle_palette3(8, include_profile_in_warning=False),
    "P3_HOSTNAME": _handle_p3_hostname,
    "P3_PROFILENAME": _set_value("p3_printername", str),
    "P3_UPLOADFILE": _set_flag("p3_uploadfile"),
    "P3_SHOWPRINTERPAGE": _set_flag("p3_showwebbrowser"),
    "ACCESSORYMODE_MAFX": _handle_accessorymode_mafx,
    "ACCESSORYMODE_MAF": _handle_accessorymode_maf,
    "ACCESSORYMODE_MSF": _handle_accessorymode_msf,
    "P+LOADINGOFFSET": _set_value("palette_plus_loading_offset", lambda s: int(floatparameter(s))),
    "P+PPM": _set_value("palette_plus_ppm", floatparameter),
    "SPLICEOFFSET": _set_value("splice_offset", floatparameter, "SPLICE OFFSET: {:-5.2f}mm"),
    "EXTRAENDFILAMENT": _set_value("extra_runout_filament", floatparameter, "Extra filament at end of print {:-8.2f}mm"),
    "P3_MINIMALTOTALFILAMENT": _set_value("minimaltotal_filament", floatparameter, "Minimal ilament length {:-8.2f}mm"),
    "MANUAL_SWAP": _set_flag("manual_filament_swap", True, "Manual filament swap in place."),
    "BEFORESIDEWIPEGCODE": _append_value("before_sidewipe_gcode"),
    "AFTERSIDEWIPEGCODE": _append_value("after_sidewipe_gcode"),
    "AUTOLOADINGOFFSET": _set_value("autoloadingoffset", floatparameter),
    "PURGESPEEDADJUST": _handle_purgespeedadjust,
    "AUTOADDPURGE": _set_flag("autoaddsplice"),
    "POWERCHAOS": _set_flag("powerchaos"),
    "MINSTARTSPLICE": _handle_minstartsplice,
    "FIRMWARE_PURGE_LENGTH": _set_value("firmwarepurge", intparameter),
    "BIGBRAIN3D_BLOBSIZE": _set_value("mechpurge_blob_size", intparameter),
    "BLOBSTER_BLOBSIZE": _set_value("mechpurge_blob_size", intparameter),
    "BLOBSTER_ENGAGETIME": _set_value("blobster_engagetime", intparameter),
    "BIGBRAIN3D_SINGLEBLOB": _set_flag("single_blob"),
    "BIGBRAIN3D_BLOBSPEED": _set_value("mechpurge_blob_speed", intparameter),
    "BLOBSTER_BLOBSPEED": _set_value("mechpurge_blob_speed", intparameter),
    "BIGBRAIN3D_COOLINGTIME": _set_value("mechpurge_blob_cooling_time", intparameter),
    "BLOBSTER_COOLINGTIME": _set_value("mechpurge_blob_cooling_time", intparameter),
    "BIGBRAIN3D_PURGEPOSITION": _set_value("mechpurge_x_position", floatparameter),
    "BLOBSTER_PURGEPOSITION": _set_value("mechpurge_x_position", floatparameter),
    "BIGBRAIN3D_PURGEYPOSITION": _set_value("bigbrain3d_y_position", floatparameter),
    "BIGBRAIN3D_MOTORPOWER_HIGH": _set_value("bigbrain3d_motorpower_high", intparameter),
    "BIGBRAIN3D_MOTORPOWER_NORMAL": _set_value("bigbrain3d_motorpower_normal", intparameter),
    "BIGBRAIN3D_NUMBER_OF_WHACKS": _set_value("bigbrain3d_whacks", intparameter),
    "BIGBRAIN3D_PRIME_BLOBS": _set_value("mechpurge_prime_blobs", intparameter),
    "BLOBSTER_PRIME_BLOBS": _set_value("mechpurge_prime_blobs", intparameter),
    "BIGBRAIN3D_FAN_OFF_PAUSE": _set_value("bigbrain3d_fanoffdelay", intparameter),
    "BIGBRAIN3D_LEFT_SIDE": _set_flag("bigbrain3d_left", -1),
    "BIGBRAIN3D_CLEARANCE_MM": _set_value("mechpurge_minimalclearenceheight", floatparameter),
    "BLOBSTER_CLEARANCE_MM": _set_value("mechpurge_minimalclearenceheight", floatparameter),
    "BIGBRAIN3D_RETRACT": _set_value("mechpurge_retract", floatparameter),
    "BLOBSTER_RETRACT": _set_value("mechpurge_retract", floatparameter),
    "BIGBRAIN3D_ENABLE": _handle_bigbrain3d_enable,
    "BLOBSTER_ADVANCED": _set_flag("blobster_advanced", True, "<b>BLOBSTER ADVANCED MODE ENABLED</b>"),
    "BLOBSTER_ADVANCED_LENGTH": _handle_blobster_advanced_length,
    "BLOBSTER_ADVANCED_SPEED": _handle_blobster_advanced_speed,
    "BLOBSTER_ADVANCED_FAN": _handle_blobster_advanced_fan,
    "BLOBSTER_ENABLE": _handle_blobster_enable,
    "BIGBRAIN3D_SMARTFAN": _set_flag("mechpurge_smartfan"),
    "BLOBSTER_SMARTFAN": _set_flag("mechpurge_smartfan"),
    "MINSPLICE": _handle_minsplice,
    "MAPPHYSICALEXTRUDER": _handle_mapphysicalextruder,
    "LINEARPINGLENGTH": _handle_linearpinglength,
    "SIDEWIPELOC": _set_value("side_wipe_loc", str),
    "SIDEWIPEZHOP": _set_value("addzop", floatparameter, "Side Wipe ZHOP of {:3.2f}mm"),
    "PURGETOPSPEED": _handle_purgetopspeed,
    "WIPEFEEDRATE": _set_value("wipe_feedrate", floatparameter),
    "SIDEWIPEMINY": _set_value("sidewipe_miny", floatparameter),
    "SIDEWIPEMAXY": _set_value("sidewipe_maxy", floatparameter),
    "SIDEWIPECORRECTION": _handle_sidewipecorrection,
    "PURGETOWERDELTA": _handle_purgetowerdelta,
    "FULLPURGEREDUCTION": _handle_fullpurgereduction,
    "CHECKVERSION": _handle_checkversion,
    "DO_NOT_GENERATE_M0": _set_flag("generate_M0", False),
    "CONSOLEWAIT": _set_flag("consolewait"),
    "FINISH_MOVES_M400": _handle_finish_moves_m400,
    "KLIPPER_TOOLCHANGE": _set_flag("klipper"),
    "IGNOREWARNINGS": _set_flag("ignore_warnings"),
    "ABSOLUTEEXTRUDER": _set_flag("absolute_extruder", True, "Convert to absolute extrusion parameters"),
}


# SECTION P2PP Parameter parsing


def check_config_parameters(keyword, value):
    keyword = keyword.upper().strip()
    if value is None:
        value = ""
    handler = _DIRECTIVE_HANDLERS.get(keyword)
    if handler is not None:
        handler(value)
