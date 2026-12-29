#!/usr/bin/env python3
"""Compare supplied multiset count observations with exact literal evidence."""
import argparse
from collections import Counter
import json
import os
import stat
import sys

MAX_BYTES = 262144
MAX_INPUT = 512
MAX_OBSERVED = 1024
MAX_INT = 2147483647
FIELDS = ("before", "after", "delta")


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def reject_constant(_value):
    raise ValueError("nonfinite JSON constant")


def bounded_int(value):
    if len(value.lstrip("-")) > 10:
        raise ValueError("integer magnitude exceeds bound")
    number = int(value)
    if abs(number) > MAX_INT:
        raise ValueError("integer magnitude exceeds bound")
    return number


def read_evidence(path):
    initial = os.lstat(path)
    if not stat.S_ISREG(initial.st_mode):
        raise ValueError("input must be a regular non-symlink file")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        current = os.fstat(stream.fileno())
        if not stat.S_ISREG(current.st_mode):
            raise ValueError("input must be a regular file")
        if (initial.st_dev, initial.st_ino) != (current.st_dev, current.st_ino):
            raise ValueError("input identity changed while opening")
        if current.st_size > MAX_BYTES:
            raise ValueError("input exceeds byte bound")
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds byte bound")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object,
                      parse_int=bounded_int, parse_constant=reject_constant)


def token(value):
    if (type(value) is not str or len(value) > 128
            or any(0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("token must be a bounded Unicode string")
    return value


def array(value, limit):
    if type(value) is not list or len(value) > limit:
        raise ValueError("missing or oversized array")
    return value


def audit(data):
    if (type(data) is not dict or not {"before", "after"} <= data.keys()
            or not data.keys() <= {"before", "after", "observed"}):
        raise ValueError("expected before/after and optional observed")
    before = [token(v) for v in array(data["before"], MAX_INPUT)]
    after = [token(v) for v in array(data["after"], MAX_INPUT)]
    observed = {}
    for row in array(data.get("observed", []), MAX_OBSERVED):
        if (type(row) is not dict or "token" not in row
                or not row.keys() <= {"token", *FIELDS}):
            raise ValueError("invalid observed row")
        key = token(row["token"])
        if key in observed:
            raise ValueError("duplicate observed token")
        values = {}
        for field in FIELDS:
            if field not in row:
                continue
            value = row[field]
            if (type(value) is not int or abs(value) > MAX_INT
                    or (field != "delta" and value < 0)):
                raise ValueError("invalid observed integer")
            values[field] = value
        observed[key] = values
    bc, ac = Counter(before), Counter(after)
    rows = []
    summary = {"PASS": 0, "FAIL": 0, "REVIEW": 0}
    for key in dict.fromkeys(before + after + list(observed)):
        actual = observed.get(key)
        if key not in bc and key not in ac:
            expected, status = None, "FAIL"
        else:
            expected = {"before": bc[key], "after": ac[key],
                        "delta": ac[key] - bc[key]}
            if actual is not None and any(expected[k] != v for k, v in actual.items()):
                status = "FAIL"
            elif actual is None or len(actual) != len(FIELDS):
                status = "REVIEW"
            else:
                status = "PASS"
        summary[status] += 1
        rows.append({"token": key, "expected": expected,
                     "observed": actual, "status": status})
    status = "FAIL" if summary["FAIL"] else "REVIEW" if summary["REVIEW"] else "PASS"
    return {"status": status, "rows": rows, "summary": summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="bounded JSON evidence file")
    args = parser.parse_args()
    try:
        report = audit(read_evidence(args.input))
    except (OSError, ValueError, RecursionError) as err:
        print("Invalid evidence:", str(err), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return {"PASS": 0, "FAIL": 1, "REVIEW": 3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
