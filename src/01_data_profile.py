
import pandas as pd
import os
import glob

# Project data location
DATA_PATH = "data/raw"

print("=" * 60)
print("ZIPPTO - DATA QUALITY PROFILING")
print("=" * 60)

files = glob.glob(os.path.join(DATA_PATH, "*.csv"))

for file in files:
    df = pd.read_csv(file)
    name = os.path.basename(file)

    print("\n" + "=" * 60)
    print("FILE:", name)
    print("=" * 60)

    print("\nRows:", len(df))
    print("Columns:", len(df.columns))

    print("\nColumn data types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nDuplicate rows:", df.duplicated().sum())

    print("\nSample records:")
    print(df.head(3).to_string(index=False))

    print("\n" + "-" * 60)

print("\nDATA PROFILING COMPLETED")
