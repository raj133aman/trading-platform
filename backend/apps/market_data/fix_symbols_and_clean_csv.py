import pandas as pd
import re

# Load the CSV
csv_path = 'london_stock_exchange_companies.csv'
df = pd.read_csv(csv_path)

# Helper: known symbol corrections (add more as needed)
symbol_corrections = {
    'Volkswagen': 'VOW3',
    'Novo Nordisk': 'NOVO-B',
    'Devon Energy': 'DVN',
    'Credit Suisse': 'CSGN',
    'Roche': 'ROG',
    'Mercedes': 'MBG',
    'Sanofi': 'SAN',
    'Siemens': 'SIE',
    'BMW': 'BMW',
    'Bayer': 'BAYN',
    'Allianz': 'ALV',
    'Deutsche Bank': 'DBK',
    'Ferrari': 'RACE',
    'Stellantis': 'STLA',
    'Pirelli': 'PIRC',
    'Telecom Italia': 'TIT',
    'TIM': 'TIT',
    'Terna': 'TRN',
    'Snam': 'SRG',
    'Atlantia': 'ATL',
    'Luxottica': 'LUX',
    'Prysmian': 'PRY',
    'Tenaris': 'TEN',
    'TechnipFMC': 'FTI',
    'Subsea 7': 'SUBC',
    'Yara': 'YAR',
    'Equinor': 'EQNR',
    'DNB': 'DNB',
    'Telenor': 'TEL',
    'Orkla': 'ORK',
    'Norsk Hydro': 'NHY',
    'Aker BP': 'AKRBP',
    'Frontline': 'FRO',
    'BW LPG': 'BWLPG',
    'Golden Ocean': 'GOGL',
    'Star Bulk': 'SBLK',
    'Euronav': 'EURN',
    'Teekay': 'TK',
    'Golar LNG': 'GLNG',
    'Flex LNG': 'FLNG',
    'Avance Gas': 'AVANCE',
    'Hafnia': 'HAFNI',
    'Scorpio Tankers': 'STNG',
    'DHT Holdings': 'DHT',
    'International Seaways': 'INSW',
    'Ardmore Shipping': 'ASC',
    'Torm': 'TRMD',
    'Pyxis Tankers': 'PXS',
    'StealthGas': 'GASS',
    'GasLog': 'GLOG',
    'GasLog Partners': 'GLOP',
    'Cool Co': 'COOL',
    'New Fortress Energy': 'NFE',
    'Cheniere Energy': 'LNG',
    'Tellurian': 'TELL',
    'NextDecade': 'NEXT',
    'Venture Global LNG': 'VGL',
    'Sempra Energy': 'SRE',
    'Kinder Morgan': 'KMI',
    'Enterprise Products': 'EPD',
    'Energy Transfer': 'ET',
    'ONEOK': 'OKE',
    'Williams': 'WMB',
    'Plains All American': 'PAA',
    'Magellan Midstream': 'MMP',
    'MPLX': 'MPLX',
    'Phillips 66 Partners': 'PSXP',
    'Buckeye Partners': 'BPL',
    'NuStar Energy': 'NS',
    'Delek US': 'DK',
    'PBF Energy': 'PBF',
    'Valero Energy': 'VLO',
    'Marathon Petroleum': 'MPC',
    'Phillips 66': 'PSX',
    'Chevron': 'CVX',
    'ExxonMobil': 'XOM',
    'ConocoPhillips': 'COP',
    'EOG Resources': 'EOG',
    'Pioneer Natural Resources': 'PXD',
    'Occidental Petroleum': 'OXY',
    'Diamondback Energy': 'FANG',
    'Devon Energy': 'DVN',
    'Hess': 'HES',
    'Marathon Oil': 'MRO',
    'Apache': 'APA',
    'Noble Energy': 'NBL',
    'Cimarex Energy': 'XEC',
    'Cabot Oil & Gas': 'COG',
    'EQT': 'EQT',
    'Range Resources': 'RRC',
    'Southwestern Energy': 'SWN',
    'Antero Resources': 'AR',
    'Chesapeake Energy': 'CHK',
    'Continental Resources': 'CLR',
    'Parsley Energy': 'PE',
    'WPX Energy': 'WPX',
    'Concho Resources': 'CXO',
    'Anadarko Petroleum': 'APC',
}

def fix_symbol(symbol, name):
    # If symbol is not all uppercase or is a company name, try to fix
    if not re.match(r'^[A-Z0-9.-]+$', str(symbol)) or symbol == name:
        return symbol_corrections.get(name, symbol)
    return symbol

# Apply corrections
df['symbol'] = [fix_symbol(row['symbol'], row['name']) for _, row in df.iterrows()]

# Remove duplicates (keep first occurrence)
df = df.drop_duplicates(subset=['symbol'], keep='first')

# Save cleaned CSV
cleaned_path = 'london_stock_exchange_companies.csv'
df.to_csv(cleaned_path, index=False)
print(f"Cleaned and fixed CSV saved as: {cleaned_path}") 