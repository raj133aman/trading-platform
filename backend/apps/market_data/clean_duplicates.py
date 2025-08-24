import pandas as pd
import os

def clean_duplicates():
    # Read the CSV file
    csv_path = 'london_stock_exchange_companies.csv'
    
    if not os.path.exists(csv_path):
        print(f"File {csv_path} not found!")
        return
    
    # Read the CSV
    df = pd.read_csv(csv_path)
    
    # Get initial count
    initial_count = len(df)
    print(f"Initial number of companies: {initial_count}")
    
    # Remove duplicates based on symbol (keeping the first occurrence)
    df_cleaned = df.drop_duplicates(subset=['symbol'], keep='first')
    
    # Get final count
    final_count = len(df_cleaned)
    print(f"Final number of companies after removing duplicates: {final_count}")
    print(f"Removed {initial_count - final_count} duplicate entries")
    
    # Save the cleaned data back to the same file
    df_cleaned.to_csv(csv_path, index=False)
    print(f"Cleaned CSV saved to {csv_path}")
    
    # Display some statistics
    print(f"\nUnique sectors: {df_cleaned['sector'].nunique()}")
    print(f"Unique currencies: {df_cleaned['currency'].nunique()}")
    print(f"Average market cap: {df_cleaned['market_cap_mil'].mean():.0f} million")

if __name__ == "__main__":
    clean_duplicates() 