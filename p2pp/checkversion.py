__author__ = 'Tom Van den Eede'
__copyright__ = 'Copyright 2018-2022, Palette2 Splicer Post Processing Project'
__credits__ = ['Tom Van den Eede',
               'Tim Brookman'
               ]
__license__ = 'GPLv3'
__maintainer__ = 'Tom Van den Eede'
__email__ = 'P2PP@pandora.be'

import requests

MASTER = "https://raw.githubusercontent.com/cfelicio/p2pp/master/version.py"
DEFAULT_TIMEOUT = 5


def get_version(_url_, timeout=DEFAULT_TIMEOUT):
    """Fetch remote version.py over verified HTTPS and return 'M.mm.bbb' or '0.0'."""
    try:
        response = requests.get(_url_, timeout=timeout)
        response.raise_for_status()
        lines = response.text.splitlines()

        _maj = -1
        _min = -1
        _bld = -1

        for line in lines:
            if line.startswith("MajorVersion"):
                _maj = int(line[line.find("=") + 1:])
            if line.startswith("MinorVersion"):
                _min = int(line[line.find("=") + 1:])
            if line.startswith("Build"):
                _bld = int(line[line.find("=") + 1:])

        if _maj == -1 or _min == -1 or _bld == -1:
            return "0.0"

        return "{}.{:02}.{:03}".format(_maj, _min, _bld)
    except (requests.RequestException, ValueError):
        return "0.0"
