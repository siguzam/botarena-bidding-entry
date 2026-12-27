import os
from pathlib import Path
import shutil


def main():
    entry = Path(__file__).with_name("entry.txt")
    text = entry.read_text(encoding="utf-8")
    length = len(text)
    assert 1 <= length <= 1000
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(entry, output_dir / "entry.txt")
    print(length)


if __name__ == "__main__":
    main()
