__author__ = 'Tom Van den Eede'
__copyright__ = 'Copyright 2018-2022, Palette2 Splicer Post Processing Project'
__credits__ = ['Tom Van den Eede',
               'Tim Brookman'
               ]
__license__ = 'GPLv3'
__maintainer__ = 'Tom Van den Eede'
__email__ = 'P2PP@pandora.be'

import math
import p2pp.gcode as gcode
import p2pp.variables as v
from p2pp.formatnumbers import hexify_float

# SECTION PPLUS PING GCODE

acc_first_pause = """
;PING PAUSE 1 START
{}
G4 S0
G4 P4000
G1
G4 P4000
G1
G4 P4000
G1
G4 P1000
G1
;PING PAUSE 1 END
{}
G1 F{}
"""
acc_second_pause = """
;PING PAUSE 2 START
{}
G4 S0
G4 P4000
G1
G4 P3000
G1
{}
G1 F{}
;PING PAUSE 2 END"""


# SECTION PING chk ACC/CONN

def check_first_ping_condition():
    return (v.total_material_extruded - v.last_ping_extruder_position) > (v.ping_interval-19.0)


def check_connected_ping():

    if (not v.accessory_mode or v.connected_accessory_mode) and check_first_ping_condition():
        v.ping_interval = v.ping_interval * v.ping_length_multiplier
        v.ping_interval = min(v.max_ping_interval, v.ping_interval)
        v.last_ping_extruder_position = v.total_material_extruded
        v.ping_extruder_position.append(v.last_ping_extruder_position)

        gcode.issue_code(
            "; --- P2PP - INSERT PING CODE {} after {:-10.4f}mm of extrusion".format(len(v.ping_extruder_position),
                                                                                     v.last_ping_extruder_position))
        # wait for the planning buffer to clear
        gcode.issue_code(v.finish_moves)


        # insert O31 commands format depending on device
        if v.palette3:
            if v.connected_accessory_mode:
                gcode.issue_code("; --- P2PP - The next line requires Octoprint printing with the P3PING plugin!!")
                gcode.issue_code("O40 L{:.2f} mm".format(v.last_ping_extruder_position + v.autoloadingoffset))
                #O40 will trigger octorpint plugin to send the ping command onto the P3 Directly
            else:
                gcode.issue_code("O31 L{:.2f} mm".format(v.last_ping_extruder_position + v.autoloadingoffset))
        else:
            gcode.issue_code("O31 {}".format(hexify_float(v.last_ping_extruder_position + v.autoloadingoffset)))

        gcode.issue_code("; --- P2PP - END PING CODE", True)

# SECTION ACC MODE PING 1 and 2

def get_ping_retract_code():
    if v.absolute_extruder:
        return "G1 E{} F7200".format(v.absolute_counter-3), "G1 E{} F7200".format(v.absolute_counter)
    else:
        return "G1 E-3.000 F7200", "G1 E3.000 F7200"

def check_accessorymode_first():
    if (v.accessory_mode and not v.connected_accessory_mode) and check_first_ping_condition():

        rt, urt = get_ping_retract_code()

        v.acc_ping_left = 20
        gcode.issue_code("; ------------------------------------", True)
        gcode.issue_code("; --- P2PP - ACCESSORY MODE PING PART 1", True)
        gcode.issue_code(acc_first_pause.format(rt, urt, v.keep_speed))
        gcode.issue_code("; -------------------------------------", True)


def interpollate(_from, _to, _part):
    if _part == 0:
        return _from
    else:
        return _from + (_to - _from) * _part


def _parse_arc_ij(other_params):
    """Extract (I, J) arc center offsets from g[gcode.OTHER], or None if absent."""
    i_val = None
    j_val = None
    for token in other_params.split():
        if len(token) > 1 and token[0] == "I":
            try:
                i_val = float(token[1:])
            except ValueError:
                return None
        elif len(token) > 1 and token[0] == "J":
            try:
                j_val = float(token[1:])
            except ValueError:
                return None
    if i_val is None and j_val is None:
        return None
    i_val = 0.0 if i_val is None else i_val
    j_val = 0.0 if j_val is None else j_val
    if i_val == 0.0 and j_val == 0.0:
        return None
    return i_val, j_val


def _split_arc_move(cmd, prev_x, prev_y, cur_x, cur_y, i_val, j_val, proc, e1, e2):
    """Split a G2 (CW) or G3 (CCW) circular arc at fraction `proc` into two arcs."""
    cx = prev_x + i_val
    cy = prev_y + j_val
    radius = math.hypot(i_val, j_val)
    a0 = math.atan2(prev_y - cy, prev_x - cx)
    a1 = math.atan2(cur_y - cy, cur_x - cx)

    sweep = a1 - a0
    if cmd == "G3":
        while sweep <= 0.0:
            sweep += 2.0 * math.pi
    else:
        while sweep >= 0.0:
            sweep -= 2.0 * math.pi

    amid = a0 + sweep * proc
    int_x = cx + radius * math.cos(amid)
    int_y = cy + radius * math.sin(amid)
    i2 = cx - int_x
    j2 = cy - int_y

    first_cmd = "{} X{:.4f} Y{:.4f} I{:.4f} J{:.4f} E{:.4f}".format(
        cmd, int_x, int_y, i_val, j_val, e1
    )
    second_cmd = "{} X{:.4f} Y{:.4f} I{:.4f} J{:.4f} E{:.4f}".format(
        cmd, cur_x, cur_y, i2, j2, e2
    )
    return first_cmd, second_cmd


def check_accessorymode_second(e, g=None):
    nextline = None
    rval = False
    if (v.accessory_mode and not v.connected_accessory_mode) and (v.acc_ping_left > 0):

        if v.acc_ping_left >= e:
            v.acc_ping_left -= e
        else:

            proc = v.acc_ping_left / e
            e1 = v.acc_ping_left
            e2 = e - e1
            arc_ij = None
            if g is not None and g[gcode.COMMAND] in ("G2", "G3"):
                arc_ij = _parse_arc_ij(g[gcode.OTHER])
            if arc_ij is not None:
                first_cmd, nextline = _split_arc_move(
                    g[gcode.COMMAND],
                    v.previous_position_x,
                    v.previous_position_y,
                    v.current_position_x,
                    v.current_position_y,
                    arc_ij[0],
                    arc_ij[1],
                    proc,
                    e1,
                    e2,
                )
                gcode.issue_code(first_cmd)
            else:
                int_x = interpollate(v.previous_position_x, v.current_position_x, proc)
                int_y = interpollate(v.previous_position_y, v.current_position_y, proc)
                gcode.issue_code("G1 X{:.4f} Y{:.4f} E{:.4f}".format(int_x, int_y, e1))
                nextline = "G1 X{:.4f} Y{:.4f} E{:.4f}".format(v.current_position_x, v.current_position_y, e2)
            v.acc_ping_left = 0
            rval = True
        if v.acc_ping_left <= 0.1:
            gcode.issue_code("; -------------------------------------", True)
            gcode.issue_code("; --- P2PP - ACCESSORY MODE PING PART 2", True)
            rt, urt = get_ping_retract_code()
            gcode.issue_code(acc_second_pause.format(rt, urt, v.keep_speed))
            gcode.issue_code("; -------------------------------------", True)
            v.ping_interval = v.ping_interval * v.ping_length_multiplier
            v.ping_interval = min(v.max_ping_interval, v.ping_interval)
            v.last_ping_extruder_position = v.total_material_extruded
            v.ping_extruder_position.append(v.total_material_extruded - 20 + v.acc_ping_left)
            v.ping_extrusion_between_pause.append(20 - v.acc_ping_left)
            v.acc_ping_left = 0

            if nextline:
                gcode.issue_code(nextline)

    return rval
