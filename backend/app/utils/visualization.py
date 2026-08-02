import matplotlib.pyplot as plt
from PIL import Image
from pathlib import Path
from typing import List
from app.schemas import SearchResult


def display_results(results: List[SearchResult]):
    """Visualizes search results."""
    if not results:
        print("No results found.")
        return

    n = len(results)
    fig, axes = plt.subplots(1, n, figsize=(4 * n, 4))
    if n == 1:
        axes = [axes]

    for ax, res in zip(axes, results):
        img = Image.open(res.image)
        ax.imshow(img)
        ax.set_title(f"{Path(res.image).name}\nScore: {res.score:.3f}")
        ax.axis("off")

    plt.tight_layout()

    output_path = "search_results.png"

    try:
        plt.savefig(
            output_path,
            dpi=200,
            bbox_inches="tight",
        )
        print(f"Results saved to: {output_path}")
    except Exception as e:
        print(f"Failed to save figure: {e}")

    plt.show()
    plt.close()
