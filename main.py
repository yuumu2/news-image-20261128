import os
from pathlib import Path
from shutil import copyfile


if __name__ == "__main__":
    output = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output.mkdir(parents=True, exist_ok=True)
    copyfile(Path(__file__).with_name("entry_image.jpg"), output / "entry.png")
