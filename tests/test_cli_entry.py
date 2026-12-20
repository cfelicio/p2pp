"""Verify both P2PP.py --cli and p2pp:main --cli stay Qt-free (AUD-004)."""

import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run_probe(code, extra_args=()):
    with tempfile.TemporaryDirectory() as shim_dir:
        # Provide minimal requests_toolbelt stub so this test stays independent of
        # whether optional GUI upload progress deps are installed in the test host.
        with open(os.path.join(shim_dir, "requests_toolbelt.py"), "w", encoding="utf-8") as fh:
            fh.write("MultipartEncoder = object\nMultipartEncoderMonitor = object\n")
        env = os.environ.copy()
        env["PYTHONPATH"] = shim_dir + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        return subprocess.run(
            [sys.executable, "-B", "-c", code, *extra_args],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )


def test_p2pp_main_cli_installs_headless_shim_and_never_imports_qt():
    code = (
        "import sys, os; "
        "sys.argv = ['p2pp', '--cli']; "
        "import p2pp; "
        "rc = 0\n"
        "try:\n"
        "    p2pp.main()\n"
        "except SystemExit as e:\n"
        "    rc = e.code\n"
        "assert os.environ.get('P2PP_HEADLESS') == '1'\n"
        "assert sys.modules.get('p2pp.gui') is sys.modules.get('p2pp.headless')\n"
        "assert not any(m == 'PyQt5' or m.startswith('PyQt5.') for m in sys.modules)\n"
        "assert rc == 1\n"
        "print('OK')"
    )
    res = _run_probe(code)
    assert res.returncode == 0, f"STDOUT={res.stdout}\nSTDERR={res.stderr}"
    assert "Usage:" in res.stdout


def test_root_script_cli_installs_headless_shim_and_never_imports_qt():
    code = (
        "import runpy, sys, os; "
        "sys.argv = ['P2PP.py', '--cli']; "
        "rc = 0\n"
        "try:\n"
        "    runpy.run_path('P2PP.py', run_name='__main__')\n"
        "except SystemExit as e:\n"
        "    rc = e.code\n"
        "assert os.environ.get('P2PP_HEADLESS') == '1'\n"
        "assert sys.modules.get('p2pp.gui') is sys.modules.get('p2pp.headless')\n"
        "assert not any(m == 'PyQt5' or m.startswith('PyQt5.') for m in sys.modules)\n"
        "assert rc == 1\n"
        "print('OK')"
    )
    res = _run_probe(code)
    assert res.returncode == 0, f"STDOUT={res.stdout}\nSTDERR={res.stderr}"
    assert "Usage:" in res.stdout


if __name__ == "__main__":
    test_p2pp_main_cli_installs_headless_shim_and_never_imports_qt()
    test_root_script_cli_installs_headless_shim_and_never_imports_qt()
    print("PASS: CLI entry headless tests")
