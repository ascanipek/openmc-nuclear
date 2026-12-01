"""Use the existing validated V2 ZIP importer with this stage's pinned assignment."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from reactor_pipeline import v2_transfer  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("zip_path")
    args = parser.parse_args()
    result = v2_transfer.import_zip(args.zip_path,
                                    output_root=HERE / "received",
                                    assignment_path=HERE / "assignment.json")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
