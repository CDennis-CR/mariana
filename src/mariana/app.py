#! /bin/env python3

from argparse import ArgumentParser

from mariana.latlon import add_latlon_args, compute_df, smart_scan


def main():
    parser = ArgumentParser(
        prog="mariana",
        exit_on_error=True,
        allow_abbrev=True,
        add_help=True,
        description="Processes a file for converting northing and easting values to longitude and latitude",
    )
    add_latlon_args(parser)

    args = parser.parse_args()
    data = smart_scan(args.file)
    output = compute_df(df=data, easting=args.easting, northing=args.northing)
    print(args.output)
    output.sink_csv(
        path=args.output,
        engine="streaming",
        decimal_comma=False,
        include_header=True,
        quote_style="necessary",
    )
