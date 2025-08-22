# Quick test script to check lot summary data structure
import sys
sys.path.append('.')

from data_utils import data_processor

# Load and process data
if not data_processor.load_data_from_csv():
    print("Failed to load CSV data")
    exit(1)

data_processor.process_limits_data()
data_processor.process_cd_data()
data_processor.process_chamber_data()
data_processor.combine_data()

# Check lot summary
if data_processor.df_lot_summary is not None:
    print("Lot Summary DataFrame Info:")
    print(f"Shape: {data_processor.df_lot_summary.shape}")
    print(f"Columns: {list(data_processor.df_lot_summary.columns)}")
    print("\nFirst few rows:")
    print(data_processor.df_lot_summary.head())
    print("\nSample query test:")
    try:
        test_result = data_processor.df_lot_summary.query("TECH_LAYER == '51_CAT' and MP == 'MP1'")
        print(f"Query result shape: {test_result.shape}")
    except Exception as e:
        print(f"Query failed: {e}")
else:
    print("Lot summary is None!")
