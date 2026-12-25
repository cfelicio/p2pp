#!/usr/bin/env python3
"""Unit tests for the Palette 3 acceptance simulator (issue #100).

Stdlib only, so it runs in CI without p2pp's requirements and without a slicer.
"""

import json
import os
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from p3_simulator import decode_float, main as sim_main, simulate, simulate_file, simulate_metafile

REAL_P3_META = {
    "version": "3.2",
    "setupId": "null",
    "printerProfile": {"id": "0" * 32, "name": "Prusa Slicer - P2PP Output"},
    "preheatTemperature": {"nozzle": [0], "bed": 0},
    "paletteNozzle": 0,
    "time": 1200,
    "length": {"1": 500, "2": 500},
    "totalLength": 1000,
    "volume": {"1": 1200, "2": 1200},
    "totalVolume": 2400,
    "inputsUsed": 2,
    "splices": 2,
    "pings": 2,
    "boundingBox": {"min": [0, 0, 0], "max": [100, 100, 10]},
    "filaments": [
        {"materialId": 1, "filamentId": 1, "type": "PLA", "name": "Red", "color": "#FF0000"},
        {"materialId": 1, "filamentId": 2, "type": "PLA", "name": "Blue", "color": "#0000FF"},
    ],
}

REAL_P3_PALETTE = {
    "version": "3.0",
    "drives": [1, 2, 0, 0],
    "splices": [{"id": 1, "length": 300.0}, {"id": 2, "length": 1000.0}],
    "pingCount": 2,
    "algorithms": [{"ingoingId": 1, "outgoingId": 1, "heat": 2, "compression": 1, "cooling": 2}],
}


def hexify_float(value):
    """Mirror of p2pp/formatnumbers.py:hexify_float (big-endian hex of float32 bits)."""
    return "D" + "{:08x}".format(struct.unpack("<I", struct.pack("<f", value))[0])


def hexify_long(value):
    """Mirror of p2pp/formatnumbers.py:hexify_long."""
    return "D" + "{:08x}".format(int(value))


def job(splices=((0, 150.0), (1, 400.0), (0, 700.0)), pings=(350.0, 700.0),
        profile="D0123456789abcdef", drives="D1ff0000Red;PLA D200ff00Green;PLA D0 D0",
        algos=1, total=900.0):
    lines = [
        "O21 D0014",
        "O22 {}".format(profile),
        "O25 {}".format(drives),
        "O26 D{:0>4x}".format(len(splices)),
        "O27 D{:0>4x}".format(len(pings)),
        "O28 D{:0>4x}".format(algos),
        "O29 D0000",
    ]
    for tool, position in splices:
        lines.append("O30 D{} {}".format(tool, hexify_float(position)))
    for position in pings:
        lines.append("O31 {} D00000000".format(hexify_float(position)))
    for _ in range(algos):
        lines.append("O32 D0 D0 D0000")
    if total is not None:
        lines.append("O1 D0 {}".format(hexify_long(int(total + 0.5))))
    return "\n".join(lines) + "\n"


class TestDecoding(unittest.TestCase):
    def test_decode_float_roundtrip(self):
        self.assertAlmostEqual(decode_float(hexify_float(123.5)), 123.5, places=3)

    def test_decode_float_matches_formatnumbers_wire_pattern(self):
        # Known p2pp.formatnumbers.hexify_float(163.7) output from golden baseline.
        self.assertAlmostEqual(decode_float("D4323b333"), 163.7, places=2)
        self.assertAlmostEqual(decode_float("D44668000"), 922.0, places=2)

    def test_decode_float_rejects_garbage(self):
        self.assertIsNone(decode_float("Dzz"))


class TestAcceptance(unittest.TestCase):
    def test_well_formed_job_is_accepted(self):
        self.assertEqual(simulate(job()), [])

    def test_empty_file_is_rejected(self):
        self.assertTrue(simulate("G1 X0 Y0\n"))

    def test_non_increasing_splices_rejected(self):
        rejects = simulate(job(splices=((0, 150.0), (1, 400.0), (0, 300.0))))
        self.assertTrue(any("023" in r for r in rejects))

    def test_short_splice_rejected(self):
        rejects = simulate(job(splices=((0, 150.0), (1, 165.0), (0, 500.0))))
        self.assertTrue(any("024" in r for r in rejects))

    def test_short_first_splice_rejected(self):
        rejects = simulate(job(splices=((0, 20.0), (1, 400.0), (0, 700.0))))
        self.assertTrue(any("024" in r for r in rejects))

    def test_splice_from_unused_drive_rejected(self):
        rejects = simulate(job(splices=((3, 150.0), (1, 400.0), (0, 700.0))))
        self.assertTrue(any("021" in r for r in rejects))

    def test_empty_printer_profile_rejected(self):
        rejects = simulate(job(profile="D"))
        self.assertTrue(any("012" in r for r in rejects))

    def test_wrong_drive_count_rejected(self):
        rejects = simulate(job(drives="D1ff0000Red;PLA D0"))
        self.assertTrue(any("010" in r for r in rejects))

    def test_bad_ping_spacing_rejected(self):
        rejects = simulate(job(pings=(350.0, 360.0)))
        self.assertTrue(any("032" in r for r in rejects))

    def test_missing_terminator_rejected(self):
        rejects = simulate(job(total=None))
        self.assertTrue(any("041" in r for r in rejects))

    def test_short_total_length_rejected(self):
        rejects = simulate(job(total=500.0))
        self.assertTrue(any("042" in r for r in rejects))

    def test_fractional_last_splice_rounded_o1_accepted(self):
        # omega.py encodes O1 as int(last_splice + 0.5), so 700.4 rounds to 700.
        self.assertEqual(
            simulate(job(splices=((0, 150.0), (1, 400.0), (0, 700.4)), total=700.4)),
            [],
        )
        rejects = simulate(job(splices=((0, 150.0), (1, 400.0), (0, 700.4)), total=699.0))
        self.assertTrue(any("042" in r for r in rejects))

    def test_no_splice_algorithm_rejected(self):
        rejects = simulate(job(algos=0))
        self.assertTrue(any("013" in r for r in rejects))


class TestMetafile(unittest.TestCase):
    def _make_zip(self, suffix, members):
        fd, path = tempfile.mkstemp(suffix=suffix)
        os.close(fd)
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in members.items():
                archive.writestr(name, content)
        self.addCleanup(lambda p=path: os.path.exists(p) and os.remove(p))
        return path

    def test_valid_metafile_accepted(self):
        self.assertEqual(
            simulate_metafile(json.dumps(REAL_P3_META), json.dumps(REAL_P3_PALETTE)),
            [],
        )

    def test_invalid_json_rejected(self):
        self.assertTrue(simulate_metafile("{not json"))

    def test_no_filaments_rejected(self):
        bad = dict(REAL_P3_META, filaments=[])
        self.assertTrue(any("102" in r for r in simulate_metafile(json.dumps(bad))))

    def test_missing_keys_and_mismatched_counts_rejected(self):
        bad_meta = dict(REAL_P3_META)
        del bad_meta["totalLength"]
        bad_palette = dict(REAL_P3_PALETTE, pingCount=9, splices=[])
        rejects = simulate_metafile(json.dumps(bad_meta), json.dumps(bad_palette))
        self.assertTrue(any("103" in r for r in rejects))
        self.assertTrue(any("114" in r for r in rejects))
        self.assertTrue(any("116" in r for r in rejects))

    def test_mcfx_zip_archive_accepted(self):
        path = self._make_zip(".mcfx", {
            "meta.json": json.dumps(REAL_P3_META),
            "palette.json": json.dumps(REAL_P3_PALETTE),
            "print.gcode": "G1 X0 Y0\n",
        })
        self.assertEqual(simulate_file(path), [])
        self.assertEqual(sim_main([path]), 0)

    def test_zip_with_gcode_extension_accepted(self):
        path = self._make_zip(".gcode", {
            "meta.json": json.dumps(REAL_P3_META),
            "palette.json": json.dumps(REAL_P3_PALETTE),
            "print.gcode": "G1 X0 Y0\n",
        })
        self.assertEqual(simulate_file(path), [])
        self.assertEqual(sim_main([path]), 0)

    def test_zip_missing_required_members_rejected(self):
        path = self._make_zip(".mcfx", {"meta.json": json.dumps(REAL_P3_META)})
        rejects = simulate_file(path)
        self.assertTrue(any("110" in r for r in rejects))
        self.assertTrue(any("120" in r for r in rejects))

    def test_mafx_archive_without_print_gcode_accepted(self):
        acc_palette = dict(REAL_P3_PALETTE, pings=[{"length": 350.0, "extrusion": 20}, {"length": 700.0, "extrusion": 20}])
        path = self._make_zip(".mafx", {
            "meta.json": json.dumps(REAL_P3_META),
            "palette.json": json.dumps(acc_palette),
        })
        self.assertEqual(simulate_file(path), [])

    def test_malformed_mcfx_rejected(self):
        path = self._make_zip(".mcfx", {
            "meta.json": "{bad",
            "palette.json": json.dumps(REAL_P3_PALETTE),
            "print.gcode": "G1 X0 Y0\n",
        })
        self.assertTrue(any("100" in r for r in simulate_file(path)))


if __name__ == "__main__":
    unittest.main(verbosity=2)