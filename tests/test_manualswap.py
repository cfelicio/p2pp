"""Unit test for manualswap.swap_unpause dynamic Z lookup (AUD-023)."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ["P2PP_HEADLESS"] = "1"
import p2pp.headless  # noqa: E402

sys.modules["p2pp.gui"] = p2pp.headless

import p2pp.manualswap as swap  # noqa: E402
import p2pp.variables as v  # noqa: E402


def test_swap_unpause_uses_runtime_z():
    v.processed_gcode = []
    v.current_position_z = 42.5
    swap.swap_unpause()
    assert v.processed_gcode == ["G1 Z42.500 F10800"], v.processed_gcode


def test_swap_unpause_respects_explicit_z():
    v.processed_gcode = []
    v.current_position_z = 42.5
    swap.swap_unpause(12.25)
    assert v.processed_gcode == ["G1 Z12.250 F10800"], v.processed_gcode


if __name__ == "__main__":
    test_swap_unpause_uses_runtime_z()
    test_swap_unpause_respects_explicit_z()
    print("PASS: manualswap tests")
