import sys
from typing import List, Optional, Tuple

from . import rules
from .checks import has_errors, needs_date, render, run_checks, show
from .model import parse_date, parse_xml


def fail(line: str) -> int:
    sys.stderr.write(line + chr(10))
    return 2


def read(path: str) -> Optional[bytes]:
    try:
        if path == "-":
            return sys.stdin.buffer.read(rules.MAX_BYTES + 1)
        with open(path, "rb") as fh:
            return fh.read(rules.MAX_BYTES + 1)
    except OSError:
        return None


def parse_args(argv: List[str]) -> Optional[Tuple[str, Optional[str], str]]:
    gse: Optional[str] = None
    date: Optional[str] = None
    path: Optional[str] = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--gse" and gse is None and i + 1 < len(argv):
            gse = argv[i + 1]
            i += 2
        elif arg == "--delivery-date" and date is None and i + 1 < len(argv):
            date = argv[i + 1]
            i += 2
        elif path is None and arg != "" and (arg == "-" or not arg.startswith("--")):
            path = arg
            i += 1
        else:
            return None
    if path is None or (gse is not None and gse not in rules.GSES):
        return None
    return gse or "fannie", date, path


def main(argv: List[str]) -> int:
    parsed = parse_args(argv)
    if parsed is None:
        return fail(rules.USAGE)
    gse, date_text, path = parsed
    date = None
    if date_text is not None:
        date = parse_date(date_text)
        if date is None:
            return fail("error: --delivery-date: expected a real date written YYYY-MM-DD")
    blob = read(path)
    if blob is None:
        return fail("error: %s: cannot read the file" % show(path))
    nodes, problem = parse_xml(blob)
    if nodes is None:
        return fail("error: %s: %s" % (show(path), problem))
    if gse == "freddie" and date is None and needs_date(nodes):
        return fail("error: --delivery-date is required when more than 4 closing-cost or down-payment groups are found (--gse freddie)")
    found = run_checks(nodes, gse, date)
    sys.stdout.write(render(gse, date_text if date_text is not None else "none", found))
    return 1 if has_errors(found) else 0


def main_cli() -> int:
    """Console-script entry point: run main() on the process arguments."""
    return main(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
