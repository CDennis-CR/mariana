import argparse
import io
from pathlib import Path

import polars as pl
from pyproj import Transformer

# 1. Initialize the transformer ONCE outside the function
TRANSFORMER = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)


def convert_batch_bng_to_latlon(easting_column: str, northing_column: str):
    def runner(series: pl.Series):
        # Extract the two struct fields as Polars Series (zero-copy to NumPy)
        easting = series.struct.field(easting_column)
        northing = series.struct.field(northing_column)

        # pyproj transforms entire arrays in C at once
        lon, lat = TRANSFORMER.transform(easting.to_numpy(), northing.to_numpy())

        # Return a Struct Series containing both new columns
        return pl.DataFrame({"latitude": lat, "longitude": lon}).to_struct()

    return runner


def convert_easting_northing_to_latlon(easting, northing):
    """
    Convert British National Grid (OSGB36) Easting/Northing to WGS84 Latitude/Longitude.

    Parameters:
        easting (float): Easting in meters (EPSG:27700)
        northing (float): Northing in meters (EPSG:27700)

    Returns:
        tuple: (latitude, longitude) in decimal degrees
    """
    try:
        # Validate inputs
        if not isinstance(easting, (int, float)) or not isinstance(
            northing, (int, float)
        ):
            raise TypeError("Easting and Northing must be numeric values.")

        # Transformer from EPSG:27700 (OSGB36) to EPSG:4326 (WGS84)
        transformer = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)

        lon, lat = transformer.transform(easting, northing)
        return lat, lon

    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"Conversion failed: {e}")


def add_latlon_args(parent_parser: argparse.ArgumentParser):
    sub_parser = parent_parser.add_subparsers(
        dest="latlon_cmd",
        required=True,
        title="Latitude & Longitude functions",
        description="A group of functions to assist conversion to latitude and longitude from other formats",
    )
    parser = sub_parser.add_parser(
        "latlon", help="Conversion to latitude and longitude from other formats"
    )

    parser.add_argument("-f", "--file", required=True, help="The file to parse")
    parser.add_argument(
        "-o", "--output", default="./output", help="Where to save results"
    )
    parser.add_argument(
        "-e",
        "--easting",
        default="easting",
        help="The column in the file representing easting values",
    )
    parser.add_argument(
        "-n",
        "--northing",
        default="northing",
        help="The column in the file representing northing values",
    )
    parser.add_argument(
        "-v", "--verbose", default=True, help="Whether it should output parse details"
    )


def clean_utf8_stream(filepath: Path) -> io.BytesIO:
    with open(filepath, "rb") as f:
        # 'replace' swaps invalid bytes with
        # Or use encoding="cp1252" if the human source uses Windows Excel/Notepad
        clean_text = f.read().decode("utf-8", errors="replace")
    return io.BytesIO(clean_text.encode("utf-8"))


def smart_scan(file_path: str | Path, verbose: bool = False) -> pl.LazyFrame:
    path = Path(file_path)
    ext = path.suffix.lower()

    # Read only the first 64 bytes to detect the format
    with open(path, "rb") as f:
        header = f.read(64)

    if not header:
        raise ValueError(f"File is empty: {path}")

    # 1. Binary Magic Bytes (Highest confidence, immune to wrong extensions)
    if header.startswith(b"PAR1"):
        if verbose:
            print("format: parquet")
        return pl.scan_parquet(clean_utf8_stream(path))

    if header.startswith(b"ARROW1"):
        if verbose:
            print("format: arrow")
        return pl.scan_ipc(clean_utf8_stream(path))

    if header.startswith((b"PK\x03\x04", b"\xd0\xcf\x11\xe0")):
        # Excel (.xlsx / .xls) does not support lazy scanning in Polars
        if verbose:
            print("format: excel")
        return pl.read_excel(clean_utf8_stream(path)).lazy()

    # 2. Gzip-compressed text (Polars auto-decompresses .gz files)
    if header.startswith(b"\x1f\x8b"):
        if ".ndjson" in ext or ".jsonl" in ext:
            if verbose:
                print("format: gzipped jsonl/ndjson")
            return pl.scan_ndjson(clean_utf8_stream(path))
        if verbose:
            print("format: gzipped csv")
        return pl.scan_csv(
            clean_utf8_stream(path), separator="\t" if ".tsv" in ext else ","
        )

    # 3. Plain-text formats (Use first non-whitespace byte + extension)
    stripped = header.lstrip()

    if stripped.startswith(b"{"):
        # Usually NDJSON/JSONL; if it's a single JSON object, fall back to read_json
        if ext == ".json":
            if verbose:
                print("format: json")
            return pl.read_json(clean_utf8_stream(path)).lazy()
        return pl.scan_ndjson(clean_utf8_stream(path))

    if stripped.startswith(b"["):
        # Standard JSON array (cannot be lazily scanned)
        if verbose:
            print("format: json")
        return pl.read_json(clean_utf8_stream(path)).lazy()

    # Default to CSV/TSV
    if verbose:
        print("format: csv")
    separator = "\t" if ext == ".tsv" else ","
    return pl.scan_csv(
        clean_utf8_stream(path), separator=separator, encoding="utf8-lossy"
    )


def compute_df(df: pl.LazyFrame, easting: str, northing: str):
    # works on both DataFrame and LazyFrame
    return df.with_columns(
        pl.struct([easting, northing])
        .map_batches(
            convert_batch_bng_to_latlon(
                easting_column=easting, northing_column=northing
            ),
            return_dtype=pl.Struct({"latitude": pl.Float64, "longitude": pl.Float64}),
        )
        .struct.unnest()
    )
