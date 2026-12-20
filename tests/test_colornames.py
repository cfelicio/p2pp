"""Unit tests for colornames.color2rgb full 8-bit red decoding (AUD-024)."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import p2pp.colornames as cn


def test_color2rgb_decodes_full_red_byte():
    assert cn.color2rgb("#FF0000") == {"r": 255, "g": 0, "b": 0}
    assert cn.color2rgb("#1F0000") == {"r": 31, "g": 0, "b": 0}
    assert cn.color2rgb("808080") == {"r": 128, "g": 128, "b": 128}
    assert cn.color2rgb("#20B2AA") != cn.color2rgb("#2FB2AA")


def test_find_nearest_colour_primary_and_dark_red():
    assert cn.find_nearest_colour("#FF0000") == "Red"
    assert cn.find_nearest_colour("#00FF00") == "Lime"
    assert cn.find_nearest_colour("#0000FF") == "Blue"
    assert cn.find_nearest_colour("#800000") == "Maroon"


if __name__ == "__main__":
    test_color2rgb_decodes_full_red_byte()
    test_find_nearest_colour_primary_and_dark_red()
    print("PASS: colornames tests")
