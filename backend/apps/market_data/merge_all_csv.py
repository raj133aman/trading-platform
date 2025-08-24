import pandas as pd
import os
import glob

def merge_all_csv_files():
    # Get all CSV files in the current directory
    csv_files = glob.glob('*.csv')
    
    # Exclude the main file and any temporary files
    csv_files = [f for f in csv_files if f != 'london_stock_exchange_companies.csv' and not f.startswith('merged_')]
    
    print(f"Found {len(csv_files)} CSV files to merge:")
    for file in csv_files:
        print(f"  - {file}")
    
    # Define column names
    column_names = ['symbol', 'name', 'sector', 'industry', 'market_cap_mil', 'exchange', 'currency']
    
    # List to store all dataframes
    all_dataframes = []
    
    # Read each CSV file
    for file in csv_files:
        try:
            # Read CSV without headers and assign column names
            df = pd.read_csv(file, header=None, names=column_names)
            print(f"Read {file}: {len(df)} rows")
            all_dataframes.append(df)
        except Exception as e:
            print(f"Error reading {file}: {e}")
    
    if not all_dataframes:
        print("No valid CSV files found to merge!")
        return
    
    # Concatenate all dataframes
    merged_df = pd.concat(all_dataframes, ignore_index=True)
    print(f"\nTotal rows after concatenation: {len(merged_df)}")
    
    # Remove duplicates based on symbol (keeping the first occurrence)
    initial_count = len(merged_df)
    merged_df = merged_df.drop_duplicates(subset=['symbol'], keep='first')
    final_count = len(merged_df)
    
    print(f"Rows after removing duplicates: {final_count}")
    print(f"Removed {initial_count - final_count} duplicate entries")
    
    # Sort by symbol for better organization
    merged_df = merged_df.sort_values('symbol')
    
    # Save the merged data
    output_file = 'merged_lse_companies.csv'
    merged_df.to_csv(output_file, index=False)
    print(f"\nMerged CSV saved as: {output_file}")
    
    # Display statistics
    print(f"\nFinal Statistics:")
    print(f"Total unique companies: {final_count}")
    print(f"Unique sectors: {merged_df['sector'].nunique()}")
    print(f"Unique currencies: {merged_df['currency'].nunique()}")
    print(f"Average market cap: {merged_df['market_cap_mil'].mean():.0f} million")
    
    # Show sample of the merged data
    print(f"\nSample of merged data:")
    print(merged_df.head(10).to_string(index=False))
    
    return output_file

if __name__ == "__main__":
    merge_all_csv_files() 