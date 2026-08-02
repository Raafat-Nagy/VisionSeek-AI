import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app import SearchEngine
from app.config import settings
from app.utils import display_results


def main():
    parser = argparse.ArgumentParser(description="CBIR Engine")
    subparsers = parser.add_subparsers(dest="command")

    # Index
    idx_p = subparsers.add_parser("index")
    idx_p.add_argument("--folder", type=str, default=str(settings.IMAGE_FOLDER))

    # Search
    src_p = subparsers.add_parser("search")
    src_p.add_argument("--text", type=str)
    src_p.add_argument("--image", type=str)
    src_p.add_argument("--top_k", type=int, default=settings.SEARCH.TOP_K)
    src_p.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Optional cosine-similarity threshold override in the range [-1, 1].",
    )

    args = parser.parse_args()
    engine = SearchEngine()

    if args.command == "index":
        engine.create_index(Path(args.folder))
    elif args.command == "search":
        if args.text:
            results = engine.search_by_text(
                args.text,
                top_k=args.top_k,
                score_threshold=args.threshold,
            )
        elif args.image:
            results = engine.search_by_image(
                args.image,
                top_k=args.top_k,
                score_threshold=args.threshold,
            )
        else:
            print("Please provide --text or --image")
            return

        print(f"\nFound {len(results)} result(s):\n")
        for i, result in enumerate(results, start=1):
            print(f"{i}. {result.image}")
            print(f"   Score : {result.score:.4f}")

        display_results(results)


if __name__ == "__main__":
    main()
