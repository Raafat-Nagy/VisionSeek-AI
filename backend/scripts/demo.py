import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app import SearchEngine
from app.utils import display_results


def run_demo():
    engine = SearchEngine()
    engine.index.load()

    print("Testing text search: 'car'")
    results = engine.search_by_text("car", top_k=3)

    print(results)
    display_results(results)


if __name__ == "__main__":
    run_demo()
