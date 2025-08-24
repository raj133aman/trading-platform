import csv
import re

RAW_FILE = 'lse_companies_raw.txt'  # Place your raw data here
CSV_FILE = 'london_stock_exchange_companies.csv'

# Define the CSV columns
COLUMNS = ['symbol', 'name', 'sector', 'industry', 'market_cap_mil', 'exchange', 'currency']

# Regex to match a line with the expected format
line_re = re.compile(r'^(.*?)\s+([A-Z0-9.]+)\s+([\w &\-]+)\s+([\w &\-]+)\s+([A-Z]{3,4})?\s*([\d,.]+)\s*([A-Z]{3,4})?$')

def parse_line(line):
    # Try to split by tab or multiple spaces
    parts = re.split(r'\t+|\s{2,}', line.strip())
    if len(parts) < 5:
        return None
    # Heuristic: last part is market cap, second last is currency, first is name+symbol
    # Try to extract symbol from the name if present
    name_symbol = parts[0].rsplit(' ', 1)
    if len(name_symbol) == 2:
        name, symbol = name_symbol
    else:
        name = name_symbol[0]
        symbol = ''
    sector = parts[1]
    industry = parts[2]
    market_cap = parts[3]
    currency = parts[4]
    # Try to extract exchange from symbol (e.g., .L or .LSE)
    exchange = 'LSE'
    return {
        'symbol': symbol,
        'name': name,
        'sector': sector,
        'industry': industry,
        'market_cap_mil': market_cap,
        'exchange': exchange,
        'currency': currency
    }

def main():
    with open(RAW_FILE, encoding='utf-8') as infile, open(CSV_FILE, 'w', newline='', encoding='utf-8') as outfile:
        writer = csv.DictWriter(outfile, fieldnames=COLUMNS)
        writer.writeheader()
        for line in infile:
            if not line.strip() or line.lower().startswith('name'):
                continue
            row = parse_line(line)
            if row:
                writer.writerow(row)

if __name__ == '__main__':
    main()

# USAGE:
# 1. Place your raw company data in 'lse_companies_raw.txt' in the same directory as this script.
# 2. Run: python import_lse_companies.py
# 3. The script will generate 'london_stock_exchange_companies.csv' ready for use by the backend. 