#!/usr/bin/env python3
""" Updates configuration with new limit on the number of market datasets. This option helps for
debugging and execution time management purposes. """

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from typing import Dict
from typing import Any
from typing import TextIO

import json
import argparse

from collections import OrderedDict


def parse_arguments() -> argparse.Namespace:
    """ Defines and parses CLI arguments.

    Returns:
        Namespace with parsed CLI arguments.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description='Limits the amount of market datasets.')
    parser.add_argument('--src-json', metavar='SRC', required=True,
                        type=str, help='Path to initial json config.')
    parser.add_argument('--dst-json', metavar='DST', required=True,
                        type=str, help='Path to final json config.')
    parser.add_argument('--limit-market', metavar='NMARKET', default=1,
                        type=int, help='Limit on the amount of market sets to consider.')
    args: argparse.Namespace = parser.parse_args()
    return args


def main(args: argparse.Namespace) -> None:
    """ Entry point to the executable script. Sets the number of market datasets to
    the amount specified in CLI arguments.

    Args:
        args: Namespace with CLI arguments.
    """
    src_json: str = args.src_json
    dst_json: str = args.dst_json
    fjson: TextIO
    with open(src_json, "r") as fjson:
        config: Dict[str, Any] = json.load(fjson, object_pairs_hook=OrderedDict)
    config["launch_config"]["market_dataset_limit"] = min(
        args.limit_market, config["launch_config"]["market_dataset_limit"])
    fdump: TextIO
    with open(dst_json, "w") as fdump:
        json.dump(config, fdump, indent=4)


if __name__ == "__main__":
    args: argparse.Namespace = parse_arguments()
    main(args)
