from pathlib import Path
import pandas as pd

FILES = {
    "road_nodes.csv": ["node_id", "latitude", "longitude"],
    "road_edges.csv": ["from_node", "to_node", "distance_m", "road_name", "road_type", "osm_way_id"],
    "locations.csv": ["osm_id", "name", "facility_type", "latitude", "longitude", "nearest_road_node", "snap_distance_m"],
}

def inspect_file(path, expected):
    df = pd.read_csv(path, low_memory=False)
    print(f"\\n{'=' * 55}\\n{path.name}\\n{'=' * 55}")
    print(f"Rows: {len(df):,} | Columns: {len(df.columns)}")
    print("Columns:", ", ".join(df.columns))
    print("\\nFirst 10 rows:")
    print(df.head(10).to_string(index=False))
    print("\\nData types:")
    print(df.dtypes.to_string())
    print("\\nMissing values:")
    print(df.isna().sum().to_string())
    print(f"Duplicate rows: {df.duplicated().sum()}")
    missing = set(expected) - set(df.columns)
    if missing:
        print("WARNING: Missing expected columns:", ", ".join(sorted(missing)))
    if "facility_type" in df:
        print("\\nFacility counts:")
        print(df["facility_type"].value_counts(dropna=False).to_string())
    if "distance_m" in df:
        print("\\nRoad distance statistics (metres):")
        print(pd.to_numeric(df["distance_m"], errors="coerce").describe().to_string())
    return df

def main():
    # Keep the CSVs next to this script, or edit this path.
    folder = Path(__file__).resolve().parent
    data = {}
    for name, expected in FILES.items():
        path = folder / name
        if not path.exists():
            print(f"Missing: {path}")
            continue
        try:
            data[name] = inspect_file(path, expected)
        except Exception as e:
            print(f"Could not read {name}: {e}")
    if not data:
        print("No CSV data loaded. Run the Mardan exporter first.")
    elif "road_nodes.csv" in data and "road_edges.csv" in data:
        nodes, edges = data["road_nodes.csv"], data["road_edges.csv"]
        if "node_id" in nodes and {"from_node", "to_node"}.issubset(edges.columns):
            ids = set(nodes["node_id"])
            bad = edges[~edges["from_node"].isin(ids) | ~edges["to_node"].isin(ids)]
            print(f"\\nEdges with missing endpoint nodes: {len(bad)}")

if __name__ == "__main__":
    main()
