"""Download a tiny curated image set for a fast end-to-end smoke test."""

from pathlib import Path
from urllib.request import Request, urlopen

# Fixed, curated URLs: unlike a search endpoint, the contents do not vary per run.
IMAGES = {
    "dog_1": "https://images.unsplash.com/photo-1552053831-71594a27632d?auto=format&fit=crop&w=512&q=80",
    "dog_2": "https://plus.unsplash.com/premium_photo-1666777247416-ee7a95235559?w=500&auto=format",
    "dog_3": "https://images.unsplash.com/photo-1534361960057-19889db9621e?w=500&auto=format&fit=crop&q=60",
    "dog_4": "https://plus.unsplash.com/premium_photo-1661892088256-0a17130b3d0d?w=500&auto=format&fit=crop&q=60",
    "dog_5": "https://images.unsplash.com/photo-1544568100-847a948585b9?w=500&auto=format&fit=crop&q=60",

    "cat_1": "https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?auto=format&fit=crop&w=512&q=80",
    "cat_2": "https://images.unsplash.com/photo-1495360010541-f48722b34f7d?w=500&auto=format&fit=crop&q=60",
    "cat_3": "https://images.unsplash.com/photo-1559624989-7b9303bd9792?w=500&auto=format&fit=crop&q=60",
    "cat_4": "https://images.unsplash.com/photo-1529778873920-4da4926a72c2?w=500&auto=format&fit=crop&q=60",
    "cat_5": "https://images.unsplash.com/photo-1518288774672-b94e808873ff?w=500&auto=format&fit=crop&q=60",
    "cat_6": "https://images.unsplash.com/photo-1608032364895-0da67af36cd2?w=500&auto=format&fit=crop&q=60",
    "cat_7": "https://images.unsplash.com/photo-1582725461742-8ecd962c260d?w=500&auto=format&fit=crop&q=60",
    "cat_8": "https://images.unsplash.com/photo-1472053092455-ee16a8b358b9?w=500&auto=format&fit=crop&q=60",
    "cat_9": "https://images.unsplash.com/photo-1560145393-2f79d01cabc5?w=500&auto=format&fit=crop&q=60",
    "cat_10": "https://images.unsplash.com/photo-1600357077527-930ccbaf7773?w=500&auto=format&fit=crop&q=60",

    "car_1": "https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=512&q=80",
    "car_2": "https://images.unsplash.com/photo-1503376780353-7e6692767b70?w=500&auto=format&fit=crop&q=60",
    "car_3": "https://images.unsplash.com/photo-1489824904134-891ab64532f1?w=500&auto=format&fit=crop&q=60",
    "car_4": "https://images.unsplash.com/photo-1552519507-da3b142c6e3d?w=500&auto=format&fit=crop&q=60",
    "car_5": "https://images.unsplash.com/photo-1537984822441-cff330075342?w=500&auto=format&fit=crop&q=60",

    "pizza": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=512&q=80",
    "flower": "https://images.unsplash.com/photo-1490750967868-88aa4486c946?auto=format&fit=crop&w=512&q=80",
}


def main() -> None:
    output = Path("data/images")
    output.mkdir(parents=True, exist_ok=True)
    for label, url in IMAGES.items():
        path = output / label.split("_")[0] / f"{label}.jpg"
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > 0:
            print(f"Keeping existing {path}")
            continue
        print(f"Downloading {label}…")
        request = Request(url, headers={"User-Agent": "Semantic-Image-Search/1.0"})
        with urlopen(request, timeout=30) as response, path.open("wb") as file:
            file.write(response.read())
    print(f"Ready: {len(IMAGES)} curated images in {output}")


if __name__ == "__main__":
    main()
