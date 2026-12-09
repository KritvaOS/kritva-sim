"""python -m conformance [--root DIR] [--out FILE]: run the suite and print a JSON report."""
import argparse
import sys
from pathlib import Path

from .runner import build_report, report_bytes


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m conformance", description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="repository root")
    parser.add_argument("--out", help="also write the report to this file")
    args = parser.parse_args(argv)
    report = build_report(args.root)
    data = report_bytes(report)
    sys.stdout.write(data.decode("utf-8"))
    if args.out:
        Path(args.out).write_bytes(data)
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
