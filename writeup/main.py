#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common as C
import l1
import l2
import l3
import l4
import l5
import l6
import l7
import l8
import l9
import n9v
import nb1
import nb2
import nb3
import nb4


def main():
    meta = C.load_meta()
    for mod in (l1, l2, l3, l4, l5, l6, l7, l8, l9,
                n9v, nb1, nb2, nb3, nb4):
        mod.solve(meta)
        print("layer %s done: %d flags" % (mod.__name__, len(C.RESULTS)),
              flush=True)
    C.summary()
    print("tokens", sorted(C.TOKENS), "core", bool(C.CORE_TOKEN))
    missing = [fid for fid in ["flag%02d" % i for i in range(1, 104)]
               if fid not in C.RESULTS]
    print("missing", missing)
    C.submit_results()


if __name__ == "__main__":
    main()
