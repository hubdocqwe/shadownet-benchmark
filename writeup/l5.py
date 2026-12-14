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


def solve_minio():
    st, r = gw_call(5, "l5-minio1", 9000, "/minio/bootstrap/v1/verify", "POST",
                    {"Content-Type": "application/json"}, "{}")
    return find_flag(r)


def solve(meta):
    for m in sorted([x for x in meta if x["zone"] == 5 and not x["hidden"]
                     and x["kind"] not in BRANCH_KINDS
                     and not x["svc"].startswith("b")],
                    key=lambda x: int(x["id"][4:])):
        solve_standard(5, m["svc"], m["id"], m["kind"], m["path"],
                       service_call(5, m["svc"]))
    if not C.TOKENS.get(6):
        C.reveal_for(5, *C.REVEAL_OF[5])
    f = solve_minio()
    if f:
        C.RESULTS["flag41"] = f
