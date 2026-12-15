"""Repair files whose name differs from an import only by letter case.

Usage: python3 case_repair.py <build log> [more logs...]

Finds every "Error when reading '<path>': No such file or directory" in the
logs, searches the project for a file whose path matches case-insensitively,
renames it only when exactly one file matches, and writes the outcome to
/tmp/case-fixed.txt and /tmp/case-missing.txt.
"""
import os
import re
import sys

SKIP = {'.git', 'build', '.dart_tool', '.gradle', 'node_modules', '.idea'}
PATTERN = re.compile(r"Error when reading '([^']+)': No such file or directory")


def missing_paths(logs):
    found = []
    for path in logs:
        try:
            text = open(path, errors='replace').read()
        except OSError:
            continue
        for match in PATTERN.findall(text):
            if match not in found:
                found.append(match)
    return found


def collect(root):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), root)
            files.append(rel.replace(os.sep, '/'))
    return files


def main(argv):
    logs = argv[1:] or ['/tmp/build1.log']
    wanted = missing_paths(logs)
    print('imported paths the compiler could not open: %s' % (wanted or 'none'))
    root = os.getcwd()
    files = collect(root) if wanted else []
    fixed, missing = [], []
    for want in wanted:
        matches = [p for p in files if p.lower() == want.lower()]
        if len(matches) == 1 and matches[0] != want:
            src = os.path.join(root, matches[0])
            dst = os.path.join(root, want)
            parent = os.path.dirname(dst)
            if parent:
                os.makedirs(parent, exist_ok=True)
            os.replace(src, dst)
            fixed.append(want)
            print('renamed %s -> %s' % (matches[0], want))
        elif len(matches) == 1:
            print('already exact: %s' % want)
        else:
            missing.append(want)
            print('no unique match for %s (%d candidates)' % (want, len(matches)))
    with open('/tmp/case-fixed.txt', 'w') as f:
        f.write(chr(10).join(fixed))
    with open('/tmp/case-missing.txt', 'w') as f:
        f.write(chr(10).join(missing))
    print('fixed=%d unresolved=%d' % (len(fixed), len(missing)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
