import argparse
import csv
import json
from pathlib import Path


def filter_products(products, category=None, max_price=None):
    filtered = []
    for item in products:
        if category and item.get("category", "").lower() != category.lower():
            continue
        if max_price is not None and item.get("price", 0) > max_price:
            continue
        filtered.append(item)
    return filtered


def write_csv(rows, output_path):
    fieldnames = ["id", "name", "category", "price", "in_stock"]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Filter JSON products and export to CSV.")
    parser.add_argument("--input", default="products.json", help="Input JSON file path")
    parser.add_argument("--output", default="filtered_products.csv", help="Output CSV file path")
    parser.add_argument("--category", default=None, help="Filter by category (e.g., Electronics)")
    parser.add_argument("--max-price", type=float, default=None, help="Maximum price filter")
    args = parser.parse_args()

    input_file = Path(args.input)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")

    with open(input_file, "r", encoding="utf-8") as f:
        products = json.load(f)

    result = filter_products(products, category=args.category, max_price=args.max_price)
    write_csv(result, args.output)
    print(f"Saved {len(result)} filtered product(s) to {args.output}")


if __name__ == "__main__":
    main()