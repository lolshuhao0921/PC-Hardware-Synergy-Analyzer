
import ast
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent

INPUT = BASE / "data" / "candidate_fps.csv"
OUTPUT = BASE / "data" / "candidate_fps_cleaned.csv"

df = pd.read_csv(INPUT)

# Convert Python bytes representations to normal strings
def clean_name(value):
    if pd.isna(value):
        return value

    value = str(value).strip()

    if value.startswith(("b'", 'b"')):
        try:
            decoded = ast.literal_eval(value)
            if isinstance(decoded, bytes):
                return decoded.decode("utf-8", errors="replace")
        except (SyntaxError, ValueError):
            pass

    return value

for column in ["CpuName", "GpuName"]:
    df[column] = df[column].apply(clean_name)

print("=== DATASET SUMMARY ===")
print("Total rows:", len(df))
print("Unique CPUs:", df["CpuName"].nunique())
print("Unique GPUs:", df["GpuName"].nunique())

pairs = df[["CpuName", "GpuName"]].drop_duplicates()
print("CPU/GPU combinations:", len(pairs))

print("\n=== MODERN HARDWARE CHECK ===")

modern_gpu = df["GpuName"].str.contains(
    r"RTX\s*50\d{2}",
    case=False,
    na=False,
    regex=True
)

modern_cpu = df["CpuName"].str.contains(
    r"9800X3D|9950X3D|9700X|9600X|7800X3D",
    case=False,
    na=False,
    regex=True
)

print("RTX 50-series rows:", modern_gpu.sum())
print("Selected modern Ryzen rows:", modern_cpu.sum())

print("\n=== FPS DATA ===")
if "FPS" in df.columns:
    fps = pd.to_numeric(df["FPS"], errors="coerce")
    print("Valid FPS rows:", fps.notna().sum())
    print(fps.describe())
else:
    print("FPS column not found.")

df.to_csv(OUTPUT, index=False)

print("\nCleaned dataset saved successfully!")
print("Location:", OUTPUT)
