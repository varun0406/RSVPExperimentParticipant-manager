import pandas as pd
import glob
import os

def process_rsvp_csv(filepath):
    print(f"Processing: {filepath}")
    try:
        # Read the CSV
        df = pd.read_csv(filepath)
        
        # Check if required columns exist to avoid errors in random csvs
        required_cols = ['T1_val', 'T2_val', 'Response', 'T1_correct', 'T2_correct']
        if not all(col in df.columns for col in required_cols):
            print(f"Skipping {filepath}: Missing one or more required columns ({required_cols})")
            return

        # Function to clean and check containment
        def is_seen(val, response):
            if pd.isna(val) or pd.isna(response):
                return 0
            
            try:
                # Convert to integer string to remove potential decimals (e.g. 2.0 -> "2")
                # Handle cases where value might be non-numeric string gracefully
                val_s = str(int(float(val)))
                resp_s = str(int(float(response)))
            except (ValueError, TypeError):
                # Fallback for non-numeric strings
                val_s = str(val)
                resp_s = str(response)
            
            return 1 if val_s in resp_s else 0

        # 1. order: Check for reversal, correct order, or NA
        # Score = 1: No reversal (e.g., 48 → 48)
        # Score = 0: Complete reversal (e.g., 48 → 84)
        # Score = NA: One or both numbers wrong/missing (e.g., 48 → 4, 48 → 58, 48 → 67)
        def calculate_order_score(row):
            t1 = row['T1_val']
            t2 = row['T2_val']
            response = row['Response']
            
            # Handle missing values
            if pd.isna(t1) or pd.isna(t2) or pd.isna(response):
                return "NA"
            
            try:
                # Convert to string and clean
                t1_str = str(int(float(t1)))
                t2_str = str(int(float(t2)))
                resp_str = str(int(float(response))) if response else ""
            except (ValueError, TypeError):
                return "NA"
            
            # Expected correct order: T1 followed by T2
            correct_order = t1_str + t2_str
            # Complete reversal: T2 followed by T1
            reversed_order = t2_str + t1_str
            
            if resp_str == correct_order:
                return 1  # No reversal
            elif resp_str == reversed_order:
                return 0  # Complete reversal
            else:
                return "NA"  # Partial, wrong, or missing numbers
        
        df['order'] = df.apply(calculate_order_score, axis=1)

        # 2. t1_seen: T1 appears in Response
        df['t1_seen'] = df.apply(lambda row: is_seen(row['T1_val'], row['Response']), axis=1)

        # 3. t2_seen: T2 appears in Response
        df['t2_seen'] = df.apply(lambda row: is_seen(row['T2_val'], row['Response']), axis=1)

        # Save the file (overwriting the original as per 'convert' request)
        # To be safe, let's allow it to overwrite.
        df.to_csv(filepath, index=False)
        print(f"Successfully converted: {filepath}")

    except pd.errors.EmptyDataError:
        print(f"Skipping empty file: {filepath}")
    except Exception as e:
        print(f"Error processing {filepath}: {e}")

def main():
    # Find all CSV files in current directory
    csv_files = glob.glob("*.csv")
    
    if not csv_files:
        print("No CSV files found in the current directory.")
        return

    print(f"Found {len(csv_files)} CSV files. Starting conversion...")
    
    for f in csv_files:
        process_rsvp_csv(f)
    
    print("All done.")

if __name__ == "__main__":
    main()
