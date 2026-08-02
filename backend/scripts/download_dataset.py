from bing_image_downloader import downloader

CATEGORIES = [
    # "dog",
    "cat",
    # "pizza",
    # "bird",
    # "car",
    # "flower",
    # "airplane",
    # "mountain",
    # "laptop",
    # "boat",
]

IMAGES_PER_CATEGORY = 10

OUTPUT_DIR = "data/images"


def main():
    for category in CATEGORIES:
        print(f"Downloading: {category}")

        downloader.download(
            category,
            limit=IMAGES_PER_CATEGORY,
            output_dir=OUTPUT_DIR,
            adult_filter_off=True,
            force_replace=False,
            timeout=30,
            verbose=True,
        )


if __name__ == "__main__":
    main()