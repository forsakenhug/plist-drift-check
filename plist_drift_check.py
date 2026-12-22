"""Compare property-list values separately from changes in the original bytes."""
import argparse
import json
from pathlib import Path
import plistlib
import sys
from xml.parsers.expat import ExpatError


def same_value(left, right):
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_value(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(same_value(a, b) for a, b in zip(left, right))
    return left == right


def check(before_bytes, after_bytes, allowed=()):
    before = plistlib.loads(before_bytes)
    after = plistlib.loads(after_bytes)
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise ValueError("both property lists must have dictionaries at the root")
    missing = object()
    changed = sorted(k for k in before.keys() | after.keys()
                     if not same_value(before.get(k, missing), after.get(k, missing)))
    first = next((i for i, (a, b) in enumerate(zip(before_bytes, after_bytes)) if a != b), None)
    if first is None and len(before_bytes) != len(after_bytes):
        first = min(len(before_bytes), len(after_bytes))
    return {"byte_identical": first is None, "first_different_byte": first,
            "changed_keys": changed,
            "unexpected_keys": [k for k in changed if k not in allowed]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--allow-key", action="append", default=[])
    args = parser.parse_args()
    try:
        result = check(Path(args.before).read_bytes(), Path(args.after).read_bytes(), set(args.allow_key))
    except (ValueError, OSError, TypeError, IndexError, OverflowError, plistlib.InvalidFileException, ExpatError) as exc:
        print(f"plist-drift-check: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(bool(result["unexpected_keys"]))


if __name__ == "__main__":
    sys.exit(main())
