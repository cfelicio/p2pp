__author__ = 'Tom Van den Eede'
__copyright__ = 'Copyright 2018-2022, Palette2 Splicer Post Processing Project'
__credits__ = ['Tom Van den Eede',
               'Tim Brookman'
               ]
__license__ = 'GPLv3'
__maintainer__ = 'Tom Van den Eede'
__email__ = 'P2PP@pandora.be'

import os
import requests

import p2pp.gui as gui
import p2pp.uifiles as uifiles
import p2pp.variables as v

DEFAULT_UPLOAD_TIMEOUT = (10, 120)
MAX_UPLOAD_BYTES = 1 << 30  # 1GB

total_bytes = 0
window = None
form = None
webwindow = None
webform = None
_QtCore = None
_QTextCursor = None


def _ensure_gui_windows():
    """Lazily load Qt widgets/windows only when an interactive GUI upload runs."""
    global window, form, webwindow, webform, _QtCore, _QTextCursor
    if os.environ.get("P2PP_HEADLESS"):
        return False
    if window is not None and webwindow is not None:
        return True
    try:
        from PyQt5 import uic, QtCore
        from PyQt5.QtGui import QTextCursor
        from PyQt5.QtWebEngineWidgets import QWebEngineView
    except (ImportError, ModuleNotFoundError):
        return False

    _QtCore = QtCore
    _QTextCursor = QTextCursor

    Form, Window = uic.loadUiType(uifiles.find_ui("SendError.ui"))
    if Window is not None:
        window = Window()
        form = Form()
        form.setupUi(window)
        window.setWindowFlag(QtCore.Qt.CustomizeWindowHint, True)
        window.setWindowFlag(QtCore.Qt.WindowCloseButtonHint, False)
        window.setWindowFlag(QtCore.Qt.WindowMinMaxButtonsHint, False)
        form.AbortButton.clicked.connect(on_clickabort)
        form.RetryButton.clicked.connect(on_clickretry)

    WebForm, WebWindow = uic.loadUiType(uifiles.find_ui("p3browser.ui"))
    if WebWindow is not None:
        webwindow = WebWindow()
        webwindow.setWindowFlags(webwindow.windowFlags() | QtCore.Qt.CustomizeWindowHint)
        webwindow.setWindowFlags(webwindow.windowFlags() & ~QtCore.Qt.WindowCloseButtonHint)
        webform = WebForm()
        webform.webBrowser = QWebEngineView()
        webform.setupUi(webwindow)
        webform.closeButton.clicked.connect(on_clickclose)

    return window is not None


def _validate_upload_file(localfile):
    try:
        file_size = os.path.getsize(localfile)
    except OSError:
        gui.log_warning("Upload file does not seem to be ready for uploading (does not exist or is inaccessible)")
        gui.log_warning("Please try uploading using a memory stick.")
        return False
    if file_size > MAX_UPLOAD_BYTES:
        gui.log_warning("Filesize ({}) exceeds 1GB.  This file cannot be uploaded.".format(file_size))
        gui.log_warning("Please use a memory stick to transfer files >1GB.")
        return False
    return True


def upload_file_http(localfile, p3file, hostname, timeout=DEFAULT_UPLOAD_TIMEOUT):
    """Upload a Palette 3 archive over HTTP without touching Qt.

    Returns (validated_host, None) on success or (validated_host_or_none, error_message)
    on validation/HTTP/network failure.
    """
    validated_host = v.validate_p3_hostname(hostname)
    if validated_host is None:
        msg = (
            "Invalid P3_HOSTNAME [{}] - only characters a-z A-Z 0-9 . _ - are allowed "
            "(max {} chars). Upload aborted."
        ).format(hostname, v.P3_HOSTNAME_MAX_LENGTH)
        return None, msg

    url = "http://{}:5000/print-file".format(validated_host)
    try:
        with open(localfile, "rb") as mcfx_file:
            response = requests.post(
                url,
                files={"printFile": (p3file, mcfx_file, "application/octet-stream")},
                timeout=timeout,
            )
    except requests.RequestException as exc:
        return validated_host, "Connection Error occurred: {}".format(exc)

    if response.ok:
        return validated_host, None
    return validated_host, "Error [{}] {}".format(response.status_code, response.reason)


# SECTION CALLBACK PROGRESS

def callback(monitor):
    if _QTextCursor is None:
        return
    pct = min(int(50 * monitor.bytes_read / (total_bytes + 1)) + 1, 50)
    newline = "|" + '█' * pct + '-' * (50 - pct) + "| {}/{}Kb [{:3}%]".format(
        int(monitor.bytes_read / 1024), int(total_bytes / 1024), pct * 2
    )
    cur = gui.form.textBrowser.textCursor()
    gui.form.textBrowser.moveCursor(_QTextCursor.End, _QTextCursor.MoveAnchor)
    gui.form.textBrowser.moveCursor(_QTextCursor.StartOfLine, _QTextCursor.MoveAnchor)
    gui.form.textBrowser.moveCursor(_QTextCursor.End, _QTextCursor.KeepAnchor)
    gui.form.textBrowser.textCursor().removeSelectedText()
    gui.form.textBrowser.textCursor().deletePreviousChar()
    gui.form.textBrowser.setTextCursor(cur)
    gui.create_logitem(newline, "blue", True)


# SECTION UPLOAD ROUTINE

def uploadfile(localfile, p3file, timeout=DEFAULT_UPLOAD_TIMEOUT):
    global total_bytes

    if not _validate_upload_file(localfile):
        if os.environ.get("P2PP_HEADLESS"):
            raise RuntimeError("Palette 3 upload aborted: file missing, inaccessible, or >1GB")
        return

    if os.environ.get("P2PP_HEADLESS"):
        validated_host, error = upload_file_http(localfile, p3file, v.p3_hostname, timeout=timeout)
        if error is not None:
            gui.log_warning(error)
            raise RuntimeError(error)
        gui.create_logitem("Upload completed ({} -> {})".format(p3file, validated_host), "blue", True)
        return

    if not _ensure_gui_windows():
        gui.log_warning("Qt GUI unavailable; falling back to headless Palette 3 upload.")
        validated_host, error = upload_file_http(localfile, p3file, v.p3_hostname, timeout=timeout)
        if error is not None:
            gui.log_warning(error)
            raise RuntimeError(error)
        gui.create_logitem("Upload completed ({} -> {})".format(p3file, validated_host), "blue", True)
        return

    from requests_toolbelt import MultipartEncoder, MultipartEncoderMonitor

    _error = None
    _validated_host = None
    v.retry_state = True

    while v.p3_hostname == "" and v.retry_state:
        form.label_5.setText("Please specify hostname or IP.\nP3_HOSTNAME config parameter missing.")
        form.RetryButton.setText("Upload")
        window.show()
        gui.app.exec()
        v.p3_hostname = form.hostname.text()

    if not v.retry_state:
        gui.close_button_enable()
        return

    form.hostname.setText(v.p3_hostname)
    form.RetryButton.setText("Retry")

    gui.create_logitem("Sending file {}  to P3 ({})".format(p3file, v.p3_hostname), "blue", True)
    gui.app.sync()

    while v.retry_state:
        _validated_host = v.validate_p3_hostname(v.p3_hostname)
        if _validated_host is None:
            gui.log_warning(
                "Invalid P3_HOSTNAME [{}] - only characters a-z A-Z 0-9 . _ - are allowed (max {} chars). Upload aborted."
                .format(v.p3_hostname, v.P3_HOSTNAME_MAX_LENGTH)
            )
            _error = "Invalid hostname - upload aborted"
            v.retry_state = False
            continue

        try:
            with open(localfile, "rb") as mcfx_file:
                gui.create_logitem("Uploading {}".format(p3file), "blue", True)
                encoder = MultipartEncoder({
                    'printFile': (p3file, mcfx_file, "application/octet-stream"),
                })
                data = MultipartEncoderMonitor(encoder, callback)
                gui.create_logitem("|" + '.' * 50 + "|", "blue", True)
                total_bytes = encoder.len
                url = "http://{}:5000/print-file".format(_validated_host)
                response = requests.post(
                    url,
                    data=data,
                    headers={'Content-Type': data.content_type},
                    timeout=timeout,
                )
                if response.ok:
                    _error = None
                    v.retry_state = False
                    gui.create_logitem("Upload completed", "blue", True)
                else:
                    _error = "Error [{}] {} ".format(response.status_code, response.reason)
        except Exception as exc:
            gui.log_warning("Could not send file ({}) to P3 ({}): {}".format(p3file, v.p3_hostname, exc))
            gui.app.sync()
            _error = "Connection Error occurred!"

        if v.p3_showwebbrowser and _error is None and webwindow is not None and _QtCore is not None:
            tgtName = "http://{}:5000".format(_validated_host)
            rotatedpage = """
            <html>
            <head>
            <style>
            div {{
              width: 800px;
              height: 500px;
              border: 1px solid black;
            }}
            div#rotDiv {{
              transform: rotate(180deg);
              transform-origin: center center;
            }}
            </style>
            </head>
            <body>
            <div id="rotDiv">
            <iframe src="{}" style="display: flex; width: 100%; height: 100%;"></iframe>
            </div>
            </body>
            </html>
                """.format(tgtName)
            try:
                if v.p3_upside_down:
                    webform.webBrowser.setHtml(rotatedpage)
                else:
                    webform.webBrowser.load(_QtCore.QUrl(tgtName))
                webwindow.show()
                gui.app.exec()
            except Exception as exc:
                gui.logexception(exc)

        if v.retry_state and _error is not None:
            form.label_5.setText(_error)
            window.show()
            gui.app.exec()
            v.p3_hostname = form.hostname.text()

    gui.close_button_enable()


# SECTION EVENT HANDLING

def on_clickretry():
    v.retry_state = True
    window.hide()
    webwindow.hide()
    gui.app.quit()


def on_clickclose():
    webwindow.hide()
    gui.close_button_enable()


def on_clickabort():
    v.retry_state = False
    gui.create_logitem("Upload aborted by user")
    window.hide()
    webwindow.hide()
    gui.app.quit()
