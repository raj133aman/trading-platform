import yfinance as yf
import pandas as pd
import time

# Example: FTSE 100 tickers (expand this list as needed)
ftse100_tickers = [
    'AAL', 'ABF', 'ADM', 'AHT', 'ANTO', 'AUTO', 'AV.', 'AVV', 'BA.', 'BARC', 'BATS', 'BDEV', 'BKG', 'BLND', 'BME',
    'BNZL', 'BP.', 'BRBY', 'BT.A', 'BTSM', 'CCH', 'CCL', 'CEY', 'CNA', 'CPG', 'CRDA', 'CRH', 'DCC', 'DGE', 'DLG',
    'DPLM', 'DRX', 'ENT', 'EXPN', 'FERG', 'FLTR', 'FRES', 'GFS', 'GLEN', 'GSK', 'HL.', 'HLMA', 'HSBA', 'HSX',
    'IAG', 'ICP', 'IHG', 'III', 'IMB', 'INF', 'INPP', 'INVP', 'IOG', 'ITRK', 'ITV', 'JD.', 'JET', 'JMAT', 'KGF',
    'LAND', 'LGEN', 'LLOY', 'LSEG', 'MNG', 'MRO', 'MKS', 'MNDI', 'NG.', 'NXT', 'OCDO', 'PFG', 'PHNX', 'POLY',
    'PRU', 'PSN', 'PSON', 'RB.', 'RDSA', 'RDSB', 'REL', 'RMV', 'RR.', 'RTO', 'SBRY', 'SDR', 'SGE', 'SGRO', 'SHP',
    'SKG', 'SL.', 'SMDS', 'SMIN', 'SMT', 'SN.', 'SPX', 'SSE', 'STAN', 'STJ', 'SVT', 'TSCO', 'TW.', 'ULVR', 'UU.',
    'VOD', 'WTB', 'WPP'
]

# Remove dots for Yahoo Finance compatibility
ftse100_tickers = [t.replace('.', '-').upper() for t in ftse100_tickers]

valid_tickers = []
for ticker in ftse100_tickers:
    yahoo_symbol = f"{ticker}.L"
    try:
        info = yf.Ticker(yahoo_symbol).info
        if info and info.get('regularMarketPrice') is not None:
            valid_tickers.append({
                'symbol': ticker,
                'name': info.get('shortName') or info.get('longName') or ticker,
                'sector': info.get('sector', ''),
                'industry': info.get('industry', ''),
                'market_cap_mil': int(info.get('marketCap', 0) / 1_000_000) if info.get('marketCap') else '',
                'exchange': 'LSE',
                'currency': info.get('currency', '')
            })
            print(f"Valid: {ticker}")
        else:
            print(f"Not found: {ticker}")
    except Exception as e:
        print(f"Error for {ticker}: {e}")
    time.sleep(0.5)  # Be polite to Yahoo Finance

# Save to CSV
df = pd.DataFrame(valid_tickers)
df.to_csv('london_stock_exchange_companies.csv', index=False)
print(f"Updated CSV with {len(valid_tickers)} valid LSE stocks.") 