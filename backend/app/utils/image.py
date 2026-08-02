from pathlib import Path
from typing import List, Set
from PIL import Image
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


def load_image(image_path: str | Path) -> Image.Image:
    """Load an image and convert it to RGB."""
    try:
        # Copy pixels while the file is open so file descriptors are released promptly.
        with Image.open(image_path) as image:
            return image.convert("RGB")
    except Exception as e:
        logger.error(f"Failed to load image at {image_path}: {e}")
        raise


def get_image_paths(folder: str | Path, extensions: Set[str]) -> List[Path]:
    """Collect all supported image files recursively."""
    folder = Path(folder)
    if not folder.exists():
        logger.warning(f"Folder {folder} does not exist.")
        return []

    image_paths = []
    for ext in extensions:
        image_paths.extend(folder.rglob(f"*{ext}"))
        image_paths.extend(folder.rglob(f"*{ext.upper()}"))

    return sorted(list(set(image_paths)))
