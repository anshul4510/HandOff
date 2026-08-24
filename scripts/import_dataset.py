import kagglehub
import pandas as pd
import os

def inspect_dataset():
    print("Downloading/Locating dataset via kagglehub...")
    # Downloads (or reuses cached) latest version, returns local cache path
    try:
        path = kagglehub.dataset_download("tedlozzo/apaches-jira-issues")
        print(f"Dataset path: {path}")
    except Exception as e:
        print(f"Error downloading dataset: {e}")
        print("Please ensure your Kaggle API token is set up correctly in ~/.kaggle/kaggle.json or ~/.kaggle/access_token")
        return

    # List all files in the directory
    files = [f for f in os.listdir(path) if f.endswith('.csv')]
    
    if not files:
        print("No CSV files found in the dataset directory.")
        return

    print("\n" + "="*50)
    print("DATASET INSPECTION")
    print("="*50)

    for file in files:
        file_path = os.path.join(path, file)
        print(f"\n--- Inspecting {file} ---")
        try:
            # Read first few rows just to get the schema, or full file if it's small enough, but let's read the whole thing if we want row counts and null rates accurately.
            # If the files are huge, this might take a bit of memory. Let's try reading the whole file.
            df = pd.read_csv(file_path, low_memory=False)
            
            print(f"Row count: {len(df)}")
            print("\nColumns and Data Types:")
            for col in df.columns:
                null_rate = df[col].isnull().mean() * 100
                print(f"  - {col}: {df[col].dtype} (Null rate: {null_rate:.2f}%)")
        except Exception as e:
            print(f"Error reading {file}: {e}")

if __name__ == "__main__":
    inspect_dataset()
