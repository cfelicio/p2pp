#!/usr/bin/env python3
"""
Golden output regression tests for p2pp.

Compares processed G-code output from `P2PP.py --cli` (run in an isolated
subprocess per fixture) against committed baselines in `tests/golden/`.
Run with --update-golden to regenerate baselines after intentional changes.
"""

import argparse
import difflib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TEST_INPUTS_DIR = Path(__file__).resolve().parent / "test_inputs"
GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
P2PP_SCRIPT = ROOT_DIR / "P2PP.py"

TEST_CASES = [
    "single_color_cube.gcode",
    "two_color_logo.gcode",
    "four_color_complex.gcode",
    "large_file_stress.gcode",
]


def run_p2pp_on_input(input_path, output_path):
    """Run P2PP.py --cli in a fresh subprocess so module globals cannot leak."""
    env = os.environ.copy()
    env.pop("SLIC3R_PP_OUTPUT_NAME", None)
    env.pop("SLIC3R_PP_HOST", None)
    result = subprocess.run(
        [sys.executable, str(P2PP_SCRIPT), "--cli", str(input_path), str(output_path)],
        cwd=str(ROOT_DIR),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"P2PP.py --cli failed on {input_path.name} (exit {result.returncode}):\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
    return Path(output_path).read_text(encoding="utf-8")


def normalize_output(output):
    """Normalize volatile header lines (version banner and processing timer)."""
    normalized = []
    for line in output.splitlines():
        if line.startswith(";--------- THIS CODE HAS BEEN PROCESSED BY P2PP v"):
            continue
        if line.startswith(";Generated with P2PP version "):
            continue
        if line.startswith(";P2PP Processing time "):
            continue
        if "Version Check:" in line:
            continue
        normalized.append(line)
    return "\n".join(normalized)


def _compare_or_update(update_golden=False):
    assert TEST_INPUTS_DIR.exists(), f"Test inputs directory not found: {TEST_INPUTS_DIR}"
    if update_golden:
        GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    else:
        assert GOLDEN_DIR.exists(), (
            f"Golden baselines directory missing: {GOLDEN_DIR} "
            "(run `python -m tests.test_golden_regression --update-golden`)"
        )

    failures = []
    for test_case in TEST_CASES:
        input_path = TEST_INPUTS_DIR / test_case
        golden_path = GOLDEN_DIR / test_case
        assert input_path.exists(), f"Test input not found: {input_path}"

        fd, tmp_output = tempfile.mkstemp(suffix=".gcode")
        os.close(fd)
        try:
            normalized_output = normalize_output(run_p2pp_on_input(input_path, tmp_output))
            if update_golden:
                golden_path.write_text(normalized_output + "\n", encoding="utf-8")
                continue

            if not golden_path.exists():
                failures.append(f"Golden baseline missing: {golden_path}")
                continue

            golden = golden_path.read_text(encoding="utf-8").rstrip("\n")
            if normalized_output != golden:
                diff = "".join(
                    list(
                        difflib.unified_diff(
                            golden.splitlines(keepends=True),
                            normalized_output.splitlines(keepends=True),
                            fromfile=f"golden/{test_case}",
                            tofile=f"actual/{test_case}",
                        )
                    )[:50]
                )
                failures.append(f"Output differs from golden for {test_case}:\n{diff}")
        finally:
            if os.path.exists(tmp_output):
                os.unlink(tmp_output)

    return failures


def test_golden_output():
    """Pytest entry point: assert all four fixtures match committed baselines."""
    failures = _compare_or_update(update_golden=False)
    assert not failures, "\n".join(failures)


def main():
    parser = argparse.ArgumentParser(description="Golden output regression tests")
    parser.add_argument(
        "--update-golden",
        action="store_true",
        help="Regenerate golden baselines from current P2PP.py --cli output",
    )
    args = parser.parse_args()
    failures = _compare_or_update(update_golden=args.update_golden)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        sys.exit(1)
    action = "Updated" if args.update_golden else "Verified"
    print(f"{action} {len(TEST_CASES)} golden regression cases.")


if __name__ == "__main__":
    main()
