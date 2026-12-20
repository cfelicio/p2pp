"""Unit tests for headless Palette 3 upload without Qt (AUD-006, AUD-014, AUD-027)."""

import os
import sys
import tempfile
import unittest.mock as mock

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ["P2PP_HEADLESS"] = "1"
import p2pp.headless  # noqa: E402

sys.modules["p2pp.gui"] = p2pp.headless

import p2pp.p3_upload as upload  # noqa: E402
import p2pp.variables as v  # noqa: E402


def _make_file():
    fd, path = tempfile.mkstemp(suffix=".mcfx")
    os.write(fd, b"PK\x03\x04dummy")
    os.close(fd)
    return path


def test_headless_upload_success_posts_printfile_with_timeout():
    path = _make_file()
    try:
        v.p3_hostname = "192.168.1.42"
        resp = mock.MagicMock(ok=True, status_code=200, reason="OK")
        with mock.patch.dict(os.environ, {"P2PP_HEADLESS": "1"}), \
             mock.patch.object(upload.requests, "post", return_value=resp) as mock_post:
            upload.uploadfile(path, "job.mcfx")
        assert mock_post.call_count == 1
        url = mock_post.call_args.args[0]
        assert url == "http://192.168.1.42:5000/print-file"
        assert "printFile" in mock_post.call_args.kwargs["files"]
        assert mock_post.call_args.kwargs["timeout"] == upload.DEFAULT_UPLOAD_TIMEOUT
        assert upload.form is None
    finally:
        os.unlink(path)


def test_headless_upload_rejects_empty_and_invalid_hostname():
    path = _make_file()
    try:
        for bad_host in ("", "evil.com/path#"):
            v.p3_hostname = bad_host
            with mock.patch.dict(os.environ, {"P2PP_HEADLESS": "1"}), \
                 mock.patch.object(upload.requests, "post") as mock_post:
                try:
                    upload.uploadfile(path, "job.mcfx")
                    raise AssertionError(f"Expected RuntimeError for host={bad_host!r}")
                except RuntimeError:
                    pass
                mock_post.assert_not_called()
    finally:
        os.unlink(path)


def test_headless_upload_raises_on_http_error_and_timeout():
    path = _make_file()
    try:
        v.p3_hostname = "p3.local"
        bad_resp = mock.MagicMock(ok=False, status_code=500, reason="Server Error")
        with mock.patch.dict(os.environ, {"P2PP_HEADLESS": "1"}), \
             mock.patch.object(upload.requests, "post", return_value=bad_resp):
            try:
                upload.uploadfile(path, "job.mcfx")
                raise AssertionError("Expected RuntimeError on HTTP 500")
            except RuntimeError as exc:
                assert "500" in str(exc)

        with mock.patch.dict(os.environ, {"P2PP_HEADLESS": "1"}), \
             mock.patch.object(upload.requests, "post", side_effect=requests.Timeout("timed out")):
            try:
                upload.uploadfile(path, "job.mcfx")
                raise AssertionError("Expected RuntimeError on timeout")
            except RuntimeError:
                pass
    finally:
        os.unlink(path)


if __name__ == "__main__":
    test_headless_upload_success_posts_printfile_with_timeout()
    test_headless_upload_rejects_empty_and_invalid_hostname()
    test_headless_upload_raises_on_http_error_and_timeout()
    print("PASS: headless P3 upload tests")
