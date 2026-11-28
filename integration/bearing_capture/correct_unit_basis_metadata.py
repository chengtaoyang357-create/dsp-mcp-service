"""Correct only the source-line citation in an already exported capture."""

import argparse
import hashlib
import os
from pathlib import Path


OLD = b"cpu1_basic.c:781-788"
NEW = b"cpu1_basic.c:795-802"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("stem")
    args = parser.parse_args()
    assert len(OLD) == len(NEW)
    for suffix in ("raw.csv", "metrics.json", "feedback.json"):
        path = args.directory / f"{args.stem}_{suffix}"
        original = path.read_bytes()
        if OLD not in original:
            if NEW in original:
                print(f"already corrected: {path.name}")
                continue
            raise ValueError(f"expected unit citation absent: {path}")
        corrected = original.replace(OLD, NEW)
        if suffix == "raw.csv":
            original_data = original[original.index(b"\n") + 1:]
            corrected_data = corrected[corrected.index(b"\n") + 1:]
            assert hashlib.sha256(original_data).digest() == hashlib.sha256(corrected_data).digest()
        temp = path.with_name(path.name + ".tmp")
        temp.write_bytes(corrected)
        os.replace(temp, path)
        print(f"corrected citation only: {path.name}")


if __name__ == "__main__":
    main()
