import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app import SearchEngine

if __name__ == "__main__":
    engine = SearchEngine()
    print("Indexing data/images...")
    engine.create_index(Path("data/images"))
