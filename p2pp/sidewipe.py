__author__ = 'Tom Van den Eede'
__copyright__ = 'Copyright 2018-2022, Palette2 Splicer Post Processing Project'
__credits__ = ['Tom Van den Eede',
               'Tim Brookman'
               ]
__license__ = 'GPLv3'
__maintainer__ = 'Tom Van den Eede'
__email__ = 'P2PP@pandora.be'

import p2pp.purgetower as purgetower
import p2pp.variables as v
from p2pp.gcode import issue_code
import p2pp.manualswap as swap
import p2pp.gui as gui


# SECTION BB3D / Blobster Shared Helpers

def setfanspeed(n):
    if n == 0:
        issue_code("M107                ; Turn FAN OFF")
    else:
        issue_code("M106 S{}           ; Set FAN Power".format(n))


def resetfanspeed():
    setfanspeed(v.saved_fanspeed)


def _emit_blob_extrusion(length):
    if v.mechpurge_smartfan:
        issue_code("G1 E{:.3f} F{}     ; Purge FAN OFF ".format(length / 4, v.mechpurge_blob_speed))
        setfanspeed(32)
        issue_code("G1 E{:.3f} F{}     ; Purge FAN 12% ".format(length / 4, v.mechpurge_blob_speed))
        setfanspeed(64)
        issue_code("G1 E{:.3f} F{}     ; Purge FAN 25% ".format(length / 4, v.mechpurge_blob_speed))
        setfanspeed(96)
        issue_code("G1 E{:.3f} F{}     ; Purge FAN 37% ".format(length / 4, v.mechpurge_blob_speed))
    else:
        issue_code("G1 E{:.3f} F{}     ; Purge Part 1 ".format(length - 8, v.mechpurge_blob_speed))
        issue_code("G1 E8.000 F{}     ; Purge Part 2 ".format(v.mechpurge_blob_speed / 2))


def _emit_blob_cool_and_flick(flick_distance):
    purgetower.largeretract(v.mechpurge_retract)
    setfanspeed(255)
    issue_code("G4 S{0:.0f}              ; blob {0}s cooling time".format(v.mechpurge_blob_cooling_time))
    issue_code("G1 X{:.3f} F10800  ; activate flicker".format(v.mechpurge_x_position - v.bigbrain3d_left * flick_distance))


def _compute_mechpurge_blobs(length, allow_single_blob=False):
    if v.bigbrain3d_matrix_blobs and v.bigbrain3d_last_toolchange >= 0:
        filin = int(v.bigbrain3d_last_toolchange / 10)
        filout = v.bigbrain3d_last_toolchange % 10
        matidx = filin * v.colors + filout
        purgeblobs = int(v.wiping_info[matidx])
        correction = 0
        length = purgeblobs * v.mechpurge_blob_size
    else:
        purgeleft = length % v.mechpurge_blob_size
        purgeblobs = int(length / v.mechpurge_blob_size)
        if purgeleft > 1:
            purgeblobs += 1
        correction = v.mechpurge_blob_size * purgeblobs - length

    if allow_single_blob and v.single_blob:
        purgeblobs = 1
        correction = 0

    return purgeblobs, length, correction


def _run_mechpurge_sequence(length, label, emit_blobs, allow_single_blob=False, adjust_motor_power=False):
    purgeblobs, length, correction = _compute_mechpurge_blobs(length, allow_single_blob=allow_single_blob)

    issue_code(";-------------------------------", True)
    issue_code("; P2PP {}: {:.0f} BLOB(S)".format(label, purgeblobs), True)
    issue_code(";-------------------------------", True)

    issue_code("; Req={:.2f}mm  Act={:.2f}mm".format(length, length + correction))
    issue_code("; Purge difference {:.2f}mm".format(correction))
    issue_code(";-------------------------------")

    if v.retraction == 0:
        purgetower.largeretract(v.mechpurge_retract)

    keep_xpos = v.current_position_x
    keep_ypos = v.current_position_y

    if v.retraction > -v.mechpurge_retract:
        diff = -v.mechpurge_retract - v.retraction
        issue_code("\nG1 E{:.3f}   ; retract to -{}mm".format(diff, v.mechpurge_retract))

    if v.bigbrain3d_y_position is not None:
        issue_code("\nG1 Y{:.3f} F8640    ; change Y position to purge equipment".format(v.bigbrain3d_y_position))

    if v.current_position_z < v.mechpurge_minimalclearenceheight:
        issue_code(
            "\nG1 Z{:.3f} F8640    ; Increase Z to prevent collission with bed".format(
                v.mechpurge_minimalclearenceheight
            )
        )

    issue_code("G1 X{:.3f} F10800  ; go near edge of bed".format(v.mechpurge_x_position - 30))

    if v.manual_filament_swap:
        swap.swap_pause("M25")
        swap.swap_unpause()

    issue_code("{}               ; wait for the print buffer to clear".format(v.finish_moves))
    if adjust_motor_power:
        v.processed_gcode.append("M907 X{}           ; increase motor power".format(v.bigbrain3d_motorpower_high))
    issue_code("; -- P2PP -- Generating {} blobs for {}mm of purge".format(purgeblobs, length), True)

    emit_blobs(purgeblobs, length)

    if not v.retraction < 0:
        purgetower.retract(v.current_tool)

    if v.current_position_z < v.mechpurge_minimalclearenceheight:
        if keep_xpos > v.bed_max_x or keep_xpos < v.bed_origin_x:
            keep_xpos = (v.bed_max_x + v.bed_origin_x) / 2
        if keep_ypos > v.bed_max_y or keep_ypos < v.bed_origin_y:
            keep_ypos = (v.bed_max_y + v.bed_origin_y) / 2

        issue_code("\nG1 X{:.3f} Y{:.3f} F8640".format(keep_xpos, keep_ypos))
        issue_code("\nG1 Z{:.4f} F8640    ; P2PP - ZHOP - return to oroginal height".format(v.current_position_z))

    resetfanspeed()
    if adjust_motor_power:
        v.processed_gcode.append("\nM907 X{}           ; reset motor power".format(v.bigbrain3d_motorpower_normal))
    issue_code("\n;-------------------------------\n", True)


# SECTION SideWipe BB3D

def generate_bb3d_blob(length, count):
    issue_code("\n;---- BIGBRAIN3D SIDEWIPE BLOB {} -- purge {:.3f}mm".format(count + 1, length), True)

    setfanspeed(0)
    if v.bigbrain3d_fanoffdelay > 0:
        issue_code("G4 P{} ; delay to let the fan spinn down".format(v.bigbrain3d_fanoffdelay))

    issue_code(
        "G1 X{:.3f} F3000   ; go near the edge of the print".format(v.mechpurge_x_position - v.bigbrain3d_left * 10))
    issue_code(
        "G1 X{:.3f} F1000   ; go to the actual wiping position".format(v.mechpurge_x_position))  # takes 2.5 seconds

    if v.retraction < 0:
        purgetower.largeunretract()

    _emit_blob_extrusion(length)
    _emit_blob_cool_and_flick(20)

    for _ in range(v.bigbrain3d_whacks):
        issue_code("G4 S1               ; Mentally prep for second whack")
        issue_code("G1 X{:.3f} F3000   ; approach for second whach".format(v.mechpurge_x_position - v.bigbrain3d_left * 10))
        issue_code("G1 X{:.3f} F1000   ; final position for whack and......".format(
            v.mechpurge_x_position))  # takes 2.5 seconds
        issue_code("G1 X{:.3f} F10800  ; WHACKAAAAA!!!!".format(v.mechpurge_x_position - v.bigbrain3d_left * 20))


def create_sidewipe_bb3d(length):
    def _emit_bb3d(purgeblobs, eff_length):
        if v.single_blob:
            generate_bb3d_blob(eff_length, 0)
        else:
            for i in range(purgeblobs):
                generate_bb3d_blob(v.mechpurge_blob_size, i)

    _run_mechpurge_sequence(
        length,
        "BB3DBLOBS",
        _emit_bb3d,
        allow_single_blob=True,
        adjust_motor_power=True,
    )


# SECTION SideWipe Blobster

def _prepare_blobster_blob(count):
    setfanspeed(0)
    if count > 0:
        issue_code("G4 P2000  ; Interblob wait")
    issue_code(
        "G1 X{:.3f} F1000   ; go to the actual wiping position".format(v.mechpurge_x_position))  # takes 2.5 seconds
    issue_code(
        "G4 P{}  ; Wait for Blobster to engage before purging".format(v.blobster_engagetime))
    if v.retraction < 0:
        purgetower.largeunretract()


def generate_blobster_blob(length, count):
    issue_code("\n;---- BLOBSTER SIDEWIPE BLOB {} -- purge {:.3f}mm".format(count + 1, length), True)
    _prepare_blobster_blob(count)
    _emit_blob_extrusion(length)
    _emit_blob_cool_and_flick(30)


def generate_blobster_advanced_blob(count):
    issue_code("\n;---- BLOBSTER ADVANCED BLOB {}".format(count + 1), True)
    _prepare_blobster_blob(count)

    try:
        for i in range(len(v.blobster_advanced_speed)):
            setfanspeed(v.blobster_advanced_fan[i])
            issue_code(
                "G1 E{:.3f} F{}     ; Purge Part {} ".format(
                    v.blobster_advanced_length[i], v.blobster_advanced_speed[i], i + 1
                )
            )
    except IndexError:
        if not v.blobsterwarning:
            gui.log_warning("BLOBSTER ERROR: THIS FILE WILL NOT PRING AS EXPECTED!!!")
            v.blobsterwarning = True

    _emit_blob_cool_and_flick(30)


def create_sidewipe_blobster(length):
    def _emit_blobster(purgeblobs, _eff_length):
        for i in range(purgeblobs):
            if v.blobster_advanced:
                generate_blobster_advanced_blob(i)
            else:
                generate_blobster_blob(v.mechpurge_blob_size, i)

    _run_mechpurge_sequence(length, "BLOBSTER", _emit_blobster)


# SECTION SideWipe - Generic

def create_side_wipe(length=0):
    if length != 0:
        v.side_wipe_length = length

    if not v.side_wipe or v.side_wipe_length == 0:
        return

    if v.bigbrain3d_purge_enabled:
        create_sidewipe_bb3d(v.side_wipe_length)
        v.side_wipe_length = 0
    elif v.blobster_purge_enabled:
        create_sidewipe_blobster(v.side_wipe_length)
        v.side_wipe_length = 0
    else:
        issue_code(";---------------------------", True)
        issue_code(";  P2PP SIDE WIPE: {:7.3f}mm".format(v.side_wipe_length), True)

        # check if the sidewipe has an additional z-hop defined, if so increase z-height with that amount
        if v.addzop > 0.0:
            issue_code("G1 Z{} ;P2PP ZHOP SIDEWIPE".format(v.current_position_z + v.addzop))

        for line in v.before_sidewipe_gcode:
            issue_code(line)

        if v.retraction == 0:
            purgetower.retract(v.current_tool)

        issue_code("G1 F8640")
        issue_code("G1 {} Y{}".format(v.side_wipe_loc, v.sidewipe_miny))

        if v.manual_filament_swap:
            swap.swap_pause("M25")
            swap.swap_unpause()

        delta_y = abs(v.sidewipe_maxy - v.sidewipe_miny)

        if v.sidewipe_maxy == v.sidewipe_miny:      # no Y movement, just purge
            purgetower.unretract(v.current_tool)
            while v.side_wipe_length > 0:
                sweep = min(v.side_wipe_length, 50)
                issue_code("G1 E{:.5f} F{}".format(sweep, v.wipe_feedrate))
                issue_code("G1 E-3.0000 F200")
                issue_code("G1 E3.0000 F200")
                v.side_wipe_length -= sweep

        else:
            sweep_base_speed = v.wipe_feedrate * 20 * delta_y / 150
            sweep_length = 20

            yrange = [v.sidewipe_maxy, v.sidewipe_miny]
            rangeidx = 0
            movefrom = v.sidewipe_miny
            moveto = yrange[rangeidx]
            numdiffs = 20
            purgetower.unretract(v.current_tool)

            while v.side_wipe_length > 0:
                sweep = min(v.side_wipe_length, sweep_length)
                v.side_wipe_length -= sweep_length
                wipe_speed = min(5000, int(sweep_base_speed / sweep))

                # split this move in very short moves to allow for faster planning buffer depletion
                diff = (moveto - movefrom) / numdiffs

                for i in range(numdiffs):
                    issue_code(
                        "G1 {} Y{:.3f} E{:.5f} F{}".format(
                            v.side_wipe_loc,
                            movefrom + (i + 1) * diff,
                            sweep / numdiffs * v.sidewipe_correction,
                            wipe_speed,
                        )
                    )

                rangeidx += 1
                movefrom = moveto
                moveto = yrange[rangeidx % 2]

        for line in v.after_sidewipe_gcode:
            issue_code(line)

        purgetower.retract(v.current_tool)

        issue_code("G1 F8640")
        issue_code(";---------------------------", True)

        v.side_wipe_length = 0
