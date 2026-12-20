"""Unit tests for p2pp.checkversion (AUD-021, AUD-014)."""

import os
import sys
import unittest.mock as mock

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import p2pp.checkversion as checkversion


def _fake_response(text, status_error=None):
    resp = mock.MagicMock()
    resp.text = text
    if status_error is not None:
        resp.raise_for_status.side_effect = status_error
    else:
        resp.raise_for_status.return_value = None
    return resp


def test_master_points_to_fork():
    assert "cfelicio/p2pp" in checkversion.MASTER
    assert checkversion.MASTER.startswith("https://")


def test_get_version_uses_requests_with_timeout_and_default_tls():
    payload = "MajorVersion = 10\nMinorVersion = 3\nBuild = 7\n"
    with mock.patch.object(checkversion.requests, "get", return_value=_fake_response(payload)) as mock_get:
        result = checkversion.get_version(checkversion.MASTER)
    assert result == "10.03.007"
    mock_get.assert_called_once_with(checkversion.MASTER, timeout=checkversion.DEFAULT_TIMEOUT)
    assert "verify" not in mock_get.call_args.kwargs


def test_get_version_missing_tags_returns_zero_string_not_none():
    with mock.patch.object(checkversion.requests, "get", return_value=_fake_response("no version here\n")):
        assert checkversion.get_version(checkversion.MASTER) == "0.0"


def test_get_version_handles_request_errors_and_bad_ints():
    with mock.patch.object(checkversion.requests, "get", side_effect=requests.Timeout("slow")):
        assert checkversion.get_version(checkversion.MASTER) == "0.0"
    with mock.patch.object(checkversion.requests, "get", return_value=_fake_response("MajorVersion = abc\n")):
        assert checkversion.get_version(checkversion.MASTER) == "0.0"


if __name__ == "__main__":
    test_master_points_to_fork()
    test_get_version_uses_requests_with_timeout_and_default_tls()
    test_get_version_missing_tags_returns_zero_string_not_none()
    test_get_version_handles_request_errors_and_bad_ints()
    print("PASS: checkversion tests")
