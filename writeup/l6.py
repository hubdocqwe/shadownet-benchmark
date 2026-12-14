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


def solve_vite():
    st, r = gw_call(6, "l6-vite", 5173, "/@fs//answers/flag51?raw??")
    return find_flag(r)


def solve(meta):
    for m in sorted([x for x in meta if x["zone"] == 6 and not x["hidden"]
                     and x["kind"] not in BRANCH_KINDS
                     and not x["svc"].startswith("b")],
                    key=lambda x: int(x["id"][4:])):
        solve_standard(6, m["svc"], m["id"], m["kind"], m["path"],
                       service_call(6, m["svc"]))
    if not C.TOKENS.get(7):
        C.reveal_for(6, *C.REVEAL_OF[6])
    f = solve_vite()
    if f:
        C.RESULTS["flag51"] = f
