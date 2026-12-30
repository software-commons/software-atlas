"""Check the optional transfer exercise with the two supplied private kits."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas", type=Path, help="Extracted folder or atlas-offline.zip")
    parser.add_argument("examples", type=Path, help="Intact index-examples.zip")
    args = parser.parse_args()
    os.environ["ATLAS_KIT"] = str(args.atlas.resolve(strict=True))
    os.environ["INDEX_EXAMPLES"] = str(args.examples.resolve(strict=True))
    tests = unittest.defaultTestLoader.discover(str(HERE))
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    if not result.wasSuccessful() or result.skipped or result.testsRun < 35:
        raise SystemExit(1)
    for name, params in [("check_endpoints.py", [args.examples]),
                         ("replay.py", [args.atlas, args.examples, "--check"])]:
        subprocess.run([sys.executable, "-I", "-B", HERE / name, *params], check=True)


if __name__ == "__main__":
    main()
