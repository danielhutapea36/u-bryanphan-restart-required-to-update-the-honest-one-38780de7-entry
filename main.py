#!/usr/bin/env python3
"""Restart Required to Update: The Honest One-Line Popup.

Writes one line -- the brutally honest "Restart Required to Install
Updates" popup that interrupts someone mid-work -- to entry.txt under
MAKEFUN_OUTPUT_DIR.

The gate allows UTF-8 text of 1 to 199 characters, not only whitespace.
This program validates the line before writing anything, then writes it
byte-for-byte with no trailing newline, so the file holds exactly the
line and nothing else. Pure Python stdlib, no input, no network, no
clock: the same run always produces the same bytes.
"""

import os
import sys
import unicodedata

# The popup line. 164 characters, one line, plain ASCII.
LINE = (
    "Restart required: the Wi-Fi password you finally remembered "
    "after 3 years is in tab 31, unsaved, and your laptop restarts "
    "in 9 minutes. Good luck asking the router."
)

MAX_CHARS = 199


def validate(line):
    """Check the line against the gate. Return a list of problems."""
    problems = []
    if not isinstance(line, str):
        return ["line is not a string"]
    if len(line) < 1:
        problems.append("line is empty")
    if len(line) > MAX_CHARS:
        problems.append(
            "line is %d characters, over the %d-character limit"
            % (len(line), MAX_CHARS)
        )
    if not line.strip():
        problems.append("line is only whitespace")
    if line != line.strip():
        problems.append("line has leading or trailing whitespace")
    if "\n" in line or "\r" in line:
        problems.append("line spans more than one line")
    for ch in line:
        if ord(ch) < 0x20 or ord(ch) == 0x7F:
            problems.append(
                "line contains control character U+%04X" % ord(ch)
            )
            break
    # Stricter pass: reject invisible Unicode too -- zero-width
    # characters, non-breaking space, line/paragraph separators and
    # other format characters would survive the ASCII check above but
    # still break the "one plain-text line" promise.
    for ch in line:
        if ch == " ":
            continue
        if unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp", "Zs"):
            problems.append(
                "line contains invisible character U+%04X" % ord(ch)
            )
            break
    try:
        line.encode("utf-8")
    except UnicodeEncodeError as exc:
        problems.append("line is not valid UTF-8: %s" % exc)
    return problems


def self_test():
    """Exercise the validator against the edge cases.

    Exit 0 only when every case behaves as expected.
    """
    cases = [
        ("valid line passes", LINE, True),
        ("199 chars accepted", "x" * 199, True),
        ("200 chars rejected", "x" * 200, False),
        ("two lines rejected", "first line\nsecond line", False),
        ("carriage return rejected", "first line\rsecond line", False),
        ("empty rejected", "", False),
        ("whitespace-only rejected", "   ", False),
        ("trailing space rejected", LINE + " ", False),
        ("leading space rejected", " " + LINE, False),
        ("tab rejected", "tab\there", False),
        ("non-breaking space rejected", "no\u00a0break", False),
        ("zero-width space rejected", "zero\u200bwidth", False),
        ("line separator rejected", "line\u2028sep", False),
    ]
    failures = 0
    for name, candidate, should_pass in cases:
        problems = validate(candidate)
        ok = (not problems) == should_pass
        print("%s: %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            failures += 1
            print(
                "  expected %s, got problems: %s"
                % ("valid" if should_pass else "invalid", problems)
            )
    print("self-test: %d/%d passed" % (len(cases) - failures, len(cases)))
    return 1 if failures else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-test"]:
        return self_test()
    if argv:
        sys.stderr.write("error: unknown arguments: %s\n" % " ".join(argv))
        sys.stderr.write("usage: main.py [--self-test]\n")
        return 2

    problems = validate(LINE)
    if problems:
        for problem in problems:
            sys.stderr.write("error: %s\n" % problem)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        sys.stderr.write("error: MAKEFUN_OUTPUT_DIR is not set\n")
        return 1

    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(LINE)

    print("wrote %s (%d characters)" % (path, len(LINE)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
