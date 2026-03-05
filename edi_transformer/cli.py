import argparse
import json
import sys

from . import __version__
from .parser import tokenize, parse_envelope
from .detector import detect_transaction_type
from .handlers import get_handler
from .errors import EDITransformerError, EDIParseError, UnsupportedTransactionError


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="edi-transformer",
        description="Parse raw EDI 204/214/990 files and output clean JSON.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  edi-transformer samples/sample_214.edi --pretty
  edi-transformer samples/sample_204.edi -o output.json --pretty
  cat samples/sample_990.edi | edi-transformer - --pretty
  edi-transformer samples/sample_214.edi --validate

Exit codes:
  0  Success
  1  File not found or unreadable
  2  EDI parse error
  3  Unsupported transaction type
        """,
    )
    parser.add_argument(
        "input_file",
        help='Path to EDI file to parse. Use "-" to read from stdin.',
    )
    parser.add_argument(
        "-o", "--output",
        metavar="FILE",
        help="Write JSON output to FILE instead of stdout.",
    )
    parser.add_argument(
        "-p", "--pretty",
        action="store_true",
        help="Pretty-print JSON output (indent=2).",
    )
    parser.add_argument(
        "-t", "--type",
        metavar="CODE",
        choices=["204", "214", "990"],
        help="Override auto-detected transaction type (204|214|990).",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate structure only; do not emit JSON. Exits 0 if valid.",
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser.parse_args(argv)


def read_input(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"[ERROR] File not found: {path}", file=sys.stderr)
        sys.exit(1)
    except PermissionError:
        print(f"[ERROR] Permission denied: {path}", file=sys.stderr)
        sys.exit(1)


def output_json(data: dict, output_path: str | None, pretty: bool) -> None:
    indent = 2 if pretty else None
    text = json.dumps(data, indent=indent, ensure_ascii=False)
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(text)
            f.write("\n")
        print(f"Output written to: {output_path}", file=sys.stderr)
    else:
        print(text)


def main(argv=None):
    args = parse_args(argv)
    raw = read_input(args.input_file)

    try:
        segments, sub_sep = tokenize(raw)
        envelope = parse_envelope(segments)
        tx_type = args.type or detect_transaction_type(segments)
        handler = get_handler(tx_type)
        result = handler.transform(segments, envelope, sub_sep)
    except EDIParseError as e:
        print(f"[ERROR] EDI parse failed: {e}", file=sys.stderr)
        sys.exit(2)
    except UnsupportedTransactionError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(3)
    except EDITransformerError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(2)

    if args.validate:
        print(f"Valid EDI {tx_type} — {len(segments)} segments parsed.", file=sys.stderr)
        sys.exit(0)

    output_json(result, args.output, args.pretty)


if __name__ == "__main__":
    main()
