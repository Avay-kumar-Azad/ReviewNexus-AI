
"""
ReviewNexus AI
Day 4 - Amazon Dataset Connection Test

Source: Amazon Reviews 2023
McAuley Lab, UC San Diego
"""

import gzip
import json
import ssl
import certifi

from urllib.request import Request, urlopen
from itertools import islice


DATASET_URL = (
    "https://mcauleylab.ucsd.edu/"
    "public_datasets/data/amazon_2023/raw/"
    "review_categories/Electronics.jsonl.gz"
)

SAMPLE_SIZE = 5


def main():

    print("=" * 60)
    print("REVIEWNEXUS AI - AMAZON DATASET TEST")
    print("=" * 60)

    print("\nConnecting to original Amazon research dataset...")
    print("Source: McAuley Lab, UC San Diego")
    print("Category: Electronics")
    print("Download method: Secure Streaming")

    # Create secure SSL context
    ssl_context = ssl.create_default_context()

    # Load updated trusted certificates
    ssl_context.load_verify_locations(
        cafile=certifi.where()
    )

    print("SSL certificate bundle loaded.")

    request = Request(
        DATASET_URL,
        headers={
            "User-Agent": "ReviewNexusAI/1.0"
        }
    )

    count = 0

    with urlopen(
        request,
        timeout=120,
        context=ssl_context
    ) as response:

        print("\nHTTP Status:", response.status)
        print("Dataset connection established.")

        with gzip.GzipFile(fileobj=response) as stream:

            for line in islice(stream, SAMPLE_SIZE):

                review = json.loads(line)
                count += 1

                print("\n" + "-" * 60)
                print(f"Review Number: {count}")
                print("-" * 60)

                print("Rating:", review.get("rating"))
                print("Title:", review.get("title"))
                print("Product ASIN:", review.get("asin"))
                print("Parent ASIN:", review.get("parent_asin"))
                print("Timestamp:", review.get("timestamp"))
                print("Helpful Votes:", review.get("helpful_vote"))

                print(
                    "Verified Purchase:",
                    review.get("verified_purchase")
                )

                review_text = review.get("text") or ""

                print("Review Text:", review_text[:200])

                if count == 1:

                    print("\nAvailable Columns:")

                    for column in review.keys():
                        print("-", column)

    if count != SAMPLE_SIZE:

        raise RuntimeError(
            f"Expected {SAMPLE_SIZE} reviews, received {count}."
        )

    print("\n" + "=" * 60)
    print("AMAZON DATASET CONNECTION TEST PASSED")
    print(f"Total Reviews Retrieved: {count}")
    print("=" * 60)


if __name__ == "__main__":
    main()
