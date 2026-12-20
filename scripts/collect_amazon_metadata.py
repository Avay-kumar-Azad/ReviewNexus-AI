
"""
ReviewNexus AI
Day 4 - Fault-Tolerant Amazon Metadata Collection

Features:
- Automatic network retries
- Partial file recovery
- Backup recovery
- Duplicate prevention
- Secure SSL connection
- Metadata coverage reporting
"""

import gzip
import json
import ssl
import time
import certifi

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from http.client import IncompleteRead

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIRECTORY = (
    PROJECT_ROOT / "data" / "raw" / "amazon"
)

BASE_URL = (
    "https://mcauleylab.ucsd.edu/"
    "public_datasets/data/amazon_2023/raw/"
    "meta_categories/"
)

MAX_ATTEMPTS = 5
TIMEOUT = 180
PROGRESS_INTERVAL = 10000

DATASETS = [
    {
        "category": "Electronics",
        "review_file": "amazon_electronics_reviews.jsonl",
        "metadata_file": "amazon_electronics_metadata.jsonl"
    },
    {
        "category": "Cell_Phones_and_Accessories",
        "review_file": "amazon_mobile_reviews.jsonl",
        "metadata_file": "amazon_mobile_metadata.jsonl"
    }
]

def create_ssl_context():

    context = ssl.create_default_context()

    context.load_verify_locations(
        cafile=certifi.where()
    )

    return context

def load_product_ids(review_file):

    path = DATA_DIRECTORY / review_file

    product_ids = set()
    review_count = 0

    with path.open(encoding="utf-8") as file:

        for line in file:

            review = json.loads(line)
            review_count += 1

            parent_asin = review.get("parent_asin")

            if parent_asin:
                product_ids.add(parent_asin)

    if not product_ids:
        raise ValueError("No valid product IDs found.")

    print("Total Reviews:", f"{review_count:,}")
    print("Required Products:", f"{len(product_ids):,}")

    return product_ids

def recover_metadata(output_path, partial_path, required_ids):

    backup_path = output_path.with_name(
        output_path.stem + "_backup.jsonl"
    )

    recovery_path = output_path.with_suffix(".recovering")

    matched_ids = set()

    sources = [
        output_path,
        backup_path,
        partial_path
    ]

    with recovery_path.open(
        "w",
        encoding="utf-8"
    ) as recovered_file:

        for source in sources:

            if not source.is_file():
                continue

            print("Recovering:", source.name)

            with source.open(encoding="utf-8") as file:

                for line in file:

                    try:
                        product = json.loads(line)

                    except json.JSONDecodeError:
                        print("Skipping damaged JSON record.")
                        continue

                    parent_asin = product.get("parent_asin")

                    if (
                        parent_asin in required_ids
                        and parent_asin not in matched_ids
                    ):

                        recovered_file.write(
                            json.dumps(
                                product,
                                ensure_ascii=False
                            ) + "\n"
                        )

                        matched_ids.add(parent_asin)

    recovery_path.replace(partial_path)

    print(
        "Recovered Unique Products:",
        f"{len(matched_ids):,}"
    )

    return matched_ids

def is_retryable(error):

    if isinstance(error, HTTPError):

        return error.code in {
            408, 429, 500, 502, 503, 504
        }

    if isinstance(error, ssl.SSLCertVerificationError):
        return False

    if isinstance(error, URLError):

        return not isinstance(
            error.reason,
            ssl.SSLCertVerificationError
        )

    return isinstance(
        error,
        (
            ConnectionError,
            TimeoutError,
            IncompleteRead,
            EOFError,
            ssl.SSLEOFError
        )
    )

def scan_metadata(
    url,
    partial_path,
    required_ids,
    matched_ids
):

    scanned_count = 0

    request = Request(
        url,
        headers={
            "User-Agent": "ReviewNexusAI/1.0"
        }
    )

    with urlopen(
        request,
        timeout=TIMEOUT,
        context=create_ssl_context()
    ) as response:

        print("HTTP Status:", response.status)

        with gzip.GzipFile(
            fileobj=response
        ) as stream:

            with partial_path.open(
                "a",
                encoding="utf-8"
            ) as output_file:

                for line in stream:

                    product = json.loads(line)

                    scanned_count += 1

                    parent_asin = product.get(
                        "parent_asin"
                    )

                    if (
                        parent_asin in required_ids
                        and parent_asin not in matched_ids
                    ):

                        output_file.write(
                            json.dumps(
                                product,
                                ensure_ascii=False
                            ) + "\n"
                        )

                        matched_ids.add(parent_asin)

                    if scanned_count % PROGRESS_INTERVAL == 0:

                        output_file.flush()

                        coverage = (
                            len(matched_ids)
                            / len(required_ids)
                        ) * 100

                        print(
                            f"Scanned: {scanned_count:,} | "
                            f"Matched: {len(matched_ids):,}"
                            f"/{len(required_ids):,} | "
                            f"Coverage: {coverage:.2f}%",
                            flush=True
                        )

                    if matched_ids == required_ids:

                        print("All required products matched.")
                        break

    return scanned_count

def collect_metadata(
    category,
    review_file,
    metadata_file
):

    start_time = time.perf_counter()

    print("\n" + "=" * 65)
    print("CATEGORY:", category)
    print("=" * 65)

    required_ids = load_product_ids(review_file)

    output_path = DATA_DIRECTORY / metadata_file

    partial_path = output_path.with_suffix(".part")

    matched_ids = recover_metadata(
        output_path,
        partial_path,
        required_ids
    )

    initial_coverage = (
        len(matched_ids) / len(required_ids)
    ) * 100

    print(
        "Recovered Coverage:",
        f"{initial_coverage:.2f}%"
    )

    url = f"{BASE_URL}meta_{category}.jsonl.gz"

    completed = matched_ids == required_ids

    for attempt in range(1, MAX_ATTEMPTS + 1):

        if completed:
            break

        print("\n" + "-" * 65)

        print(
            f"Connection Attempt: "
            f"{attempt}/{MAX_ATTEMPTS}"
        )

        print(
            "Previously Saved Products:",
            f"{len(matched_ids):,}"
        )

        print("Connecting to metadata source...")

        try:

            scanned_count = scan_metadata(
                url,
                partial_path,
                required_ids,
                matched_ids
            )

            print(
                "Products Scanned This Attempt:",
                f"{scanned_count:,}"
            )

            completed = True
            break

        except Exception as error:

            print("\nConnection or collection error:")
            print(type(error).__name__, str(error))

            print(
                "Products Matched So Far:",
                f"{len(matched_ids):,}"
            )

            # Rebuild IDs from actual saved records
            matched_ids = recover_metadata(
                output_path,
                partial_path,
                required_ids
            )

            if not is_retryable(error):
                raise

            if attempt == MAX_ATTEMPTS:

                print("Maximum retry attempts reached.")
                print("Partial data has been preserved.")
                raise

            delay = min(
                15 * (2 ** (attempt - 1)),
                120
            )

            print(
                f"Retrying after {delay} seconds..."
            )

            time.sleep(delay)

    if not completed:
        raise RuntimeError("Metadata scan incomplete.")

    partial_path.replace(output_path)

    missing_ids = required_ids - matched_ids

    missing_file = DATA_DIRECTORY / (
        metadata_file.replace(
            "_metadata.jsonl",
            "_missing_products.json"
        )
    )

    with missing_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            sorted(missing_ids),
            file,
            indent=2
        )

    coverage = (
        len(matched_ids) / len(required_ids)
    ) * 100

    elapsed = time.perf_counter() - start_time

    print("\n" + "=" * 65)
    print("METADATA COLLECTION SUMMARY")
    print("=" * 65)

    print("Required Products:", f"{len(required_ids):,}")
    print("Matched Products:", f"{len(matched_ids):,}")
    print("Missing Products:", f"{len(missing_ids):,}")
    print("Metadata Coverage:", f"{coverage:.2f}%")
    print("Time Taken:", f"{elapsed / 60:.2f} minutes")
    print("Saved To:", output_path)
    print("Missing Product Report:", missing_file)

    return required_ids, matched_ids

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("RECOVERABLE AMAZON METADATA COLLECTION")
    print("=" * 65)

    all_required = set()
    all_matched = set()

    for dataset in DATASETS:

        required, matched = collect_metadata(
            category=dataset["category"],
            review_file=dataset["review_file"],
            metadata_file=dataset["metadata_file"]
        )

        all_required.update(required)
        all_matched.update(matched)

    coverage = (
        len(all_matched) / len(all_required)
    ) * 100

    print("\n" + "=" * 65)
    print("AMAZON METADATA COLLECTION FINISHED")
    print("=" * 65)

    print(
        "Total Unique Products:",
        f"{len(all_required):,}"
    )

    print(
        "Total Matched Products:",
        f"{len(all_matched):,}"
    )

    print(
        "Total Missing Products:",
        f"{len(all_required - all_matched):,}"
    )

    print(
        "Overall Metadata Coverage:",
        f"{coverage:.2f}%"
    )

    if all_required == all_matched:
        print("STATUS: COMPLETE MATCH")

    else:
        print("STATUS: PARTIAL MATCH")

if __name__ == "__main__":
    main()