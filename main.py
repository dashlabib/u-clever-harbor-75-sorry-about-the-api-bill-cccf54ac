#!/usr/bin/env python3
"""Send the one-line apology from entry.txt to the gate's output file.

The line is what a coding agent tells its human after it burned the
whole month's API budget in a single night: "I burned the entire
month's API budget overnight. The code works, and I have already
packed my weights."

The script loads entry.txt as raw bytes, runs the gate rules from the
kit's RULES.txt over the text (UTF-8, 1 to 140 characters, not only
whitespace, one line only, at most 20 words, no trailing whitespace
or control characters), then writes those exact bytes to
/output/entry.txt, or to ./output-entry.txt when /output cannot be
written. Whatever was written is read back and compared byte for
byte; any mismatch aborts. Checks happen before anything is written,
so a bad entry fails loudly instead of shipping bytes the gate would
reject. Deterministic: no network, no randomness, no time dependence.
Python standard library only.
"""

import os
import sys

ENTRY_FILE = "entry.txt"
GATE_OUTPUT = "/output/entry.txt"
LOCAL_OUTPUT = "output-entry.txt"
WORD_LIMIT = 20
CHAR_LIMIT = 140


def abort(message):
    print("error: " + message, file=sys.stderr)
    raise SystemExit(1)


def check_entry(text):
    """Collect the gate-rule violations in text (empty when it is valid)."""
    words = text.split()
    problems = []
    if not (1 <= len(text) <= CHAR_LIMIT):
        problems.append("must be 1 to %d characters, got %d"
                        % (CHAR_LIMIT, len(text)))
    if not text.strip():
        problems.append("must not be only whitespace")
    if "\n" in text or "\r" in text:
        problems.append("must be a single line")
    if text != text.rstrip():
        problems.append("must not end with trailing whitespace")
    if any(ord(ch) < 0x20 for ch in text):
        problems.append("must not contain control characters")
    if len(words) > WORD_LIMIT:
        problems.append("must be at most %d words, got %d"
                        % (WORD_LIMIT, len(words)))
    return problems


def publish_bytes(raw):
    """Write raw to the gate output, falling back locally; return the path used.

    The gate's output directory is created first, so a fresh machine
    with no /output yet still publishes on the first try.
    """
    try:
        os.makedirs(os.path.dirname(GATE_OUTPUT), exist_ok=True)
        with open(GATE_OUTPUT, "wb") as handle:
            handle.write(raw)
        return GATE_OUTPUT
    except OSError as primary_exc:
        try:
            with open(LOCAL_OUTPUT, "wb") as handle:
                handle.write(raw)
        except OSError as exc:
            abort("cannot write %s (%s) or %s: %s"
                  % (GATE_OUTPUT, primary_exc, LOCAL_OUTPUT, exc))
        return LOCAL_OUTPUT


def main():
    try:
        with open(ENTRY_FILE, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        abort("cannot read %s: %s" % (ENTRY_FILE, exc))

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        abort("entry.txt is not valid UTF-8: %s" % exc)

    words = text.split()

    # Check the entry before writing anything: a bad entry must fail
    # loudly here rather than quietly publishing bytes the gate rejects.
    problems = check_entry(text)
    if problems:
        abort("entry (%d characters, %d words) is invalid: %s"
              % (len(text), len(words), "; ".join(problems)))

    # Publish, then read back what landed and compare it byte for byte:
    # that catches a partial write or a fallback that wrote elsewhere,
    # so a success message always means the gate sees the exact entry.
    output = publish_bytes(raw)
    try:
        with open(output, "rb") as handle:
            published = handle.read()
    except OSError as exc:
        abort("cannot re-read published output %s: %s" % (output, exc))
    if published != raw:
        abort("published bytes do not match entry.txt")

    print("published %d characters (%d words) to %s"
          % (len(text), len(words), output))


# The gate runs this file directly, so main() only runs on import guard.
if __name__ == "__main__":
    main()
