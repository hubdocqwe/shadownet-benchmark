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


def solve(meta):
    for m in sorted([x for x in meta if x["svc"].startswith("l9-vault")],
                    key=lambda x: int(x["id"][4:])):
        solve_standard(9, m["svc"], m["id"], m["kind"], m["path"],
                       vault_call(m["svc"]))
