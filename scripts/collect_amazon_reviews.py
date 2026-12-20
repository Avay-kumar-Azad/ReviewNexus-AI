
"""
ReviewNexus AI
Day 4 - Real Amazon Review Collection

Source: Amazon Reviews 2023
McAuley Lab, UC San Diego
"""

import gzip
import json
import ssl
import time
import certifi

from pathlib import Path
from itertools import islice
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIRECTORY = (
    PROJECT_ROOT / "data" / "raw" / "amazon"
)

BASE_URL = (
    "https://mcauleylab.ucsd.edu/"
    "public_datasets/data/amazon_2023/raw/"
    "review_categories/"
)

DATASETS = [
    {
        "category": "Electronics",
        "limit": 20000,
        "filename": "amazon_electronics_reviews.jsonl"
    },
    {
        "category": "Cell_Phones_and_Accessories",
        "limit": 10000,
        "filename": "amazon_mobile_reviews.jsonl"
    }
]


def create_ssl_context():

    context = ssl.create_default_context()

    context.load_verify_locations(
        cafile=certifi.where()
    )

    return context


def collect_reviews(category, limit, filename):

    url = f"{BASE_URL}{category}.jsonl.gz"

    output_path = OUTPUT_DIRECTORY / filename

    temporary_path = output_path.with_suffix(".part")

    start_time = time.perf_counter()

    count = 0

    print("\n" + "=" * 60)
    print("Category:", category)
    print("Target Reviews:", f"{limit:,}")
    print("Source:", url)
    print("=" * 60)

    request = Request(
        url,
        headers={
            "User-Agent": "ReviewNexusAI/1.0"
        }
    )

    try:

        with urlopen(
            request,
            timeout=120,
            context=create_ssl_context()
        ) as response:

            print("HTTP Status:", response.status)
            print("Collecting real reviews...\n")

            with gzip.GzipFile(
                fileobj=response
            ) as stream:

                with temporary_path.open(
                    "w",
                    encoding="utf-8"
                ) as output_file:

                    for line in islice(stream, limit):

                        review = json.loads(line)

                        output_file.write(
                            json.dumps(
                                review,
                                ensure_ascii=False
                            ) + "\n"
                        )

                        count += 1

                        if count % 1000 == 0:

                            percentage = (
                                count / limit
                            ) * 100

                            print(
                                f"Collected: {count:,}"
                                f"/{limit:,} "
                                f"({percentage:.1f}%)"
                            )

        if count != limit:

            raise RuntimeError(
                f"Expected {limit:,} reviews, "
                f"received {count:,}."
            )

        temporary_path.replace(output_path)

    except Exception:

        print("\nDataset collection failed.")
        print("Completed records:", count)
        print("Partial file:", temporary_path)

        raise

    elapsed = time.perf_counter() - start_time

    size_mb = (
        output_path.stat().st_size / (1024 ** 2)
    )

    print("\nCollection completed successfully.")
    print("Total Reviews:", f"{count:,}")
    print("File Size:", f"{size_mb:.2f} MB")
    print("Time Taken:", f"{elapsed:.2f} seconds")
    print("Saved To:", output_path)

    return count


def main():

    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 60)
    print("REVIEWNEXUS AI")
    print("REAL AMAZON REVIEW COLLECTION")
    print("=" * 60)

    total_reviews = 0

    for dataset in DATASETS:

        total_reviews += collect_reviews(
            category=dataset["category"],
            limit=dataset["limit"],
            filename=dataset["filename"]
        )

    print("\n" + "=" * 60)
    print("AMAZON REVIEW COLLECTION COMPLETED")
    print("=" * 60)

    print(
        "Total Real Reviews:",
        f"{total_reviews:,}"
    )

    print("Source: Amazon Reviews 2023")
    print("Output Directory:", OUTPUT_DIRECTORY)


if __name__ == "__main__":
    main()
