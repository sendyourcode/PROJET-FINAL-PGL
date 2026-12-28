import argparse

from . import export_snapshot

parser = argparse.ArgumentParser()
parser.add_argument("prices", nargs="?", default="prices.csv")
args = parser.parse_args()
export_snapshot(args.prices)
