"""Verify an Adverse record offline, with no Adverse account (S3).

Save a record's verification bundle (from GET /verify/<id>) to a file, then:

    python -m adverse.verify_cli bundle.json
"""

import json
import sys

from adverse.seal import verify


def main(argv):
    if len(argv) != 2:
        print("Usage: python -m adverse.verify_cli <bundle.json>")
        return 2
    with open(argv[1], encoding="utf-8") as f:
        bundle = json.load(f)
    ok, reason = verify(bundle)
    print("VERIFIED" if ok else f"FAILED VERIFICATION: {reason}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
