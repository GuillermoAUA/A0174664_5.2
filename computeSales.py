import json
import sys
import time
from pathlib import Path


def load_price_catalogue(catalogue_file):
    try:
        with open(catalogue_file, 'r', encoding='utf-8') as file:
            catalogue = json.load(file)

        if not isinstance(catalogue, dict):
            print(f"ERROR: Price catalogue must be a dictionary. "
                  f"Got {type(catalogue).__name__}")
            return {}

        return catalogue

    except FileNotFoundError:
        print(f"ERROR: Price catalogue file not found: {catalogue_file}")
        return {}
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON format in price catalogue: {e}")
        return {}
    except Exception as e:
        print(f"ERROR: Unexpected error loading price catalogue: {e}")
        return {}


def load_sales_record(sales_file):
    try:
        with open(sales_file, 'r', encoding='utf-8') as file:
            sales = json.load(file)

        # Validate sales structure
        if not isinstance(sales, list):
            print(f"ERROR: Sales record must be a list. "
                  f"Got {type(sales).__name__}")
            return []

        return sales

    except FileNotFoundError:
        print(f"ERROR: Sales record file not found: {sales_file}")
        return []
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON format in sales record: {e}")
        return []
    except Exception as e:
        print(f"ERROR: Unexpected error loading sales record: {e}")
        return []


def calculate_sale_total(sale, catalogue):
    total_cost = 0.0
    item_count = 0
    error_count = 0
    items_details = []

    if not isinstance(sale, dict):
        print(f"ERROR: Sale entry must be a dictionary, "
              f"got {type(sale).__name__}")
        return 0.0, 0, 1, []

    if 'items' not in sale:
        print(f"ERROR: Sale entry missing 'items' key: {sale}")
        return 0.0, 0, 1, []

    items = sale['items']

    if not isinstance(items, list):
        print(f"ERROR: 'items' must be a list, got {type(items).__name__}")
        return 0.0, 0, 1, []

    for item in items:
        try:
            if not isinstance(item, dict):
                print(f"ERROR: Item must be a dictionary, "
                      f"got {type(item).__name__}")
                error_count += 1
                continue

            if 'product_id' not in item or 'quantity' not in item:
                print(f"ERROR: Item missing 'product_id' or "
                      f"'quantity': {item}")
                error_count += 1
                continue

            product_id = item['product_id']
            quantity = item['quantity']

            if not isinstance(quantity, (int, float)):
                print(f"ERROR: Quantity must be numeric, "
                      f"got {type(quantity).__name__} for {product_id}")
                error_count += 1
                continue

            if quantity < 0:
                print(f"ERROR: Quantity cannot be negative: {product_id}, "
                      f"qty={quantity}")
                error_count += 1
                continue

            if str(product_id) not in catalogue:
                print(f"ERROR: Product ID not found in catalogue: "
                      f"{product_id}")
                error_count += 1
                continue

            try:
                price = float(catalogue[str(product_id)])
            except (ValueError, TypeError):
                print(f"ERROR: Invalid price for product {product_id}")
                error_count += 1
                continue

            if price < 0:
                print(f"ERROR: Price cannot be negative: {product_id}, "
                      f"price={price}")
                error_count += 1
                continue

            item_total = quantity * price
            total_cost += item_total
            item_count += 1

            items_details.append({
                'product_id': product_id,
                'quantity': quantity,
                'price': price,
                'subtotal': item_total
            })

        except Exception as e:
            print(f"ERROR: Unexpected error processing item: {e}")
            error_count += 1
            continue

    return total_cost, item_count, error_count, items_details


def compute_all_sales(price_catalogue, sales_records):
    total_sales = 0.0
    total_items = 0
    total_errors = 0
    sales_details = []

    for sale_index, sale in enumerate(sales_records, 1):
        sale_total, item_count, error_count, items = (
            calculate_sale_total(sale, price_catalogue)
        )

        total_sales += sale_total
        total_items += item_count
        total_errors += error_count

        sales_details.append({
            'sale_number': sale_index,
            'total': sale_total,
            'items_count': item_count,
            'error_count': error_count,
            'items': items
        })

    return {
        'total_sales': total_sales,
        'total_items': total_items,
        'total_errors': total_errors,
        'sales_details': sales_details
    }


def format_output(results, elapsed_time):
    output = []
    output.append("=" * 70)
    output.append("SALES COMPUTATION RESULTS")
    output.append("=" * 70)
    output.append("")

    output.append("SUMMARY")
    output.append("-" * 70)
    output.append(f"Total Sales Amount: ${results['total_sales']:.2f}")
    output.append(f"Total Items Processed: {results['total_items']}")
    output.append(f"Total Errors Encountered: {results['total_errors']}")
    num_sales = len(results['sales_details'])
    output.append(f"Number of Sales Transactions: {num_sales}")
    output.append("")

    output.append("DETAILED BREAKDOWN BY SALE")
    output.append("-" * 70)
    for sale in results['sales_details']:
        output.append(f"\nSale #{sale['sale_number']}")
        output.append(f"  Items Count: {sale['items_count']}")
        output.append(f"  Errors: {sale['error_count']}")
        output.append(f"  Sale Total: ${sale['total']:.2f}")

        if sale['items']:
            output.append("  Items:")
            for item in sale['items']:
                product_id = item['product_id']
                quantity = item['quantity']
                price = item['price']
                subtotal = item['subtotal']
                output.append(
                    f"    - Product {product_id}: {quantity} x "
                    f"${price:.2f} = ${subtotal:.2f}"
                )

    output.append("")
    output.append("=" * 70)
    output.append(f"Execution Time: {elapsed_time:.4f} seconds")
    output.append("=" * 70)

    return "\n".join(output)


def save_results(output, filename="SalesResults.txt"):
    try:
        with open(filename, 'w', encoding='utf-8') as file:
            file.write(output)
        return True
    except Exception as e:
        print(f"ERROR: Could not save results to {filename}: {e}")
        return False


def main():
    start_time = time.time()

    if len(sys.argv) != 3:
        print("ERROR: Invalid number of arguments")
        print("Usage: python computeSales.py priceCatalogue.json "
              "salesRecord.json")
        sys.exit(1)

    price_catalogue_file = sys.argv[1]
    sales_record_file = sys.argv[2]

    if not Path(price_catalogue_file).exists():
        print(f"ERROR: Price catalogue file not found: "
              f"{price_catalogue_file}")
        sys.exit(1)

    if not Path(sales_record_file).exists():
        print(f"ERROR: Sales record file not found: {sales_record_file}")
        sys.exit(1)

    price_catalogue = load_price_catalogue(price_catalogue_file)
    sales_records = load_sales_record(sales_record_file)

    if not price_catalogue:
        print("ERROR: Price catalogue is empty. Cannot proceed.")
        sys.exit(1)

    if not sales_records:
        print("ERROR: Sales record is empty. Cannot proceed.")
        sys.exit(1)

    results = compute_all_sales(price_catalogue, sales_records)

    end_time = time.time()
    elapsed_time = end_time - start_time

    output = format_output(results, elapsed_time)

    print(output)

    if save_results(output):
        print("\nResults saved to SalesResults.txt")
    else:
        print("\nWarning: Could not save results to file")


if __name__ == "__main__":
    main()
