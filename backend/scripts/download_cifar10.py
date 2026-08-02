"""Download a small, correctly labelled CIFAR-10 dataset for local CBIR testing.

Unlike web image search, CIFAR-10 ships with ground-truth class labels. Images are
small (32x32), so it is suitable for validating the upload/index/search pipeline,
not for measuring real-world retrieval quality.
"""

import argparse
import hashlib
import pickle
import tarfile
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

URL = "https://www.cs.toronto.edu/~kriz/cifar-10-python.tar.gz"
ARCHIVE_MD5 = "c58f30108f718f92721af3b95e74349a"
CLASS_NAMES = [
    # "airplane",
    # "automobile",
    "bird",
    "cat",
    "dog",
    # "deer",
    # "frog",
    # "horse",
    # "ship",
    # "truck",

]


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and hashlib.md5(destination.read_bytes()).hexdigest() == ARCHIVE_MD5:
        return
    print("Downloading the official CIFAR-10 archive (about 170 MB)…")
    request = urllib.request.Request(url, headers={"User-Agent": "Semantic-Image-Search/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response, destination.open("wb") as output:
        while chunk := response.read(1024 * 1024):
            output.write(chunk)
    checksum = hashlib.md5(destination.read_bytes()).hexdigest()
    if checksum != ARCHIVE_MD5:
        destination.unlink(missing_ok=True)
        raise RuntimeError("CIFAR-10 archive checksum failed; download was discarded.")


def load_test_batch(archive: Path) -> tuple[np.ndarray, list[int]]:
    with tarfile.open(archive, "r:gz") as tar:
        member = tar.getmember("cifar-10-batches-py/test_batch")
        source = tar.extractfile(member)
        if source is None:
            raise RuntimeError("CIFAR-10 test batch is missing from archive.")
        payload = pickle.load(source, encoding="bytes")
    images = payload[b"data"].reshape(-1, 3, 32, 32).transpose(0, 2, 3, 1)
    return images, payload[b"labels"]


def save_samples(images: np.ndarray, labels: list[int], output_dir: Path, per_class: int) -> None:
    counts: defaultdict[int, int] = defaultdict(int)
    for image, label in zip(images, labels):
        if counts[label] >= per_class:
            continue
        folder = output_dir / CLASS_NAMES[label]
        folder.mkdir(parents=True, exist_ok=True)
        Image.fromarray(image).save(folder / f"cifar10_{counts[label]:03d}.png")
        counts[label] += 1
        if len(counts) == len(CLASS_NAMES) and all(counts[index] >= per_class for index in range(len(CLASS_NAMES))):
            break
    print(f"Saved {sum(counts.values())} labelled images to {output_dir}")
    print("Classes: " + ", ".join(f"{CLASS_NAMES[i]}={counts[i]}" for i in range(len(CLASS_NAMES))))


def main() -> None:
    parser = argparse.ArgumentParser(description="Download labelled CIFAR-10 samples")
    parser.add_argument("--per-class", type=int, default=25, help="Images to save for each of 10 classes (default: 25)")
    parser.add_argument("--output", type=Path, default=Path("data/images"), help="Dataset directory relative to backend")
    args = parser.parse_args()
    if args.per_class < 1 or args.per_class > 1000:
        parser.error("--per-class must be between 1 and 1000")
    archive = Path("data/downloads/cifar-10-python.tar.gz")
    download(URL, archive)
    images, labels = load_test_batch(archive)
    save_samples(images, labels, args.output, args.per_class)


if __name__ == "__main__":
    main()
