#!/usr/bin/env python3
from typing import Dict
from typing import Any
from typing import TextIO

import json
import argparse

from collections import OrderedDict


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Limits amount of market datasets.')
    parser.add_argument('--src-json', metavar='SRC', required=True, type=str,
            help='Path to initial json config.')
    parser.add_argument('--dst-json', metavar='DST', required=True, type=str,
            help='Path to final json config.')
    parser.add_argument('--limit-market', metavar='NMARKET', default=1, type=int,
            help='limit on the amount of market sets to consider.')
    args: argparse.Namespace = parser.parse_args()
    return args

def main(args: argparse.Namespace) -> None:
    src_json: str = args.src_json
    dst_json: str = args.dst_json
    fjson: TextIO
    with open(src_json, "r") as fjson:
        config: Dict[str, Any] = json.load(fjson, object_pairs_hook=OrderedDict)
    config["launch_config"]["market_dataset_limit"] = min(args.limit_market, config["launch_config"]["market_dataset_limit"])
    fdump: TextIO
    with open(dst_json, "w") as fdump:
        json.dump(config, fdump, indent=4)


if __name__ == "__main__":
    args: argparse.Namespace = parse_arguments()
    main(args)
