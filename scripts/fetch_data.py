"""Fetch the CSV identified in the original project's MongoDB notebook."""
import hashlib
import os
from pathlib import Path
from urllib.request import urlopen

SOURCE = "https://raw.githubusercontent.com/vikashishere/YT-MLops-Proj1/1f0c38f94ad294bac4eb9a3272d62567f3ab026d/notebook/data.csv"
HASH = "3b60d1072851756367817fb155e6e755ffa79509daa806720719bc395dfbea7d"


def main():
    destination = Path(__file__).resolve().parents[1] / "data/vehicle.csv"
    destination.parent.mkdir(exist_ok=True)
    with urlopen(SOURCE, timeout=60) as response:
        data = response.read(32 * 1024 * 1024 + 1)
    if hashlib.sha256(data).hexdigest() != HASH:
        raise ValueError("Downloaded file does not match the expected dataset SHA-256.")
    temporary = destination.with_suffix(".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, destination)
    print(f"Verified dataset saved to {destination}")


if __name__ == "__main__":
    main()
