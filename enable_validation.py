#!/usr/bin/env python3
""" Executable script to enable validation mode. """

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
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description='Enables validation.')
    parser.add_argument('--src-json', metavar='SRC', required=True,
                        type=str, help='Path to initial json config.')
    parser.add_argument('--dst-json', metavar='DST', required=True,
                        type=str, help='Path to final json config.')
    args: argparse.Namespace = parser.parse_args()
    return args


def main(args: argparse.Namespace) -> None:
    """ Executable entry point.  Enables validation mode, and saves new configuration to the
    required location.

    Args:
        args: Namespace with parsed arguments.
    """
    src_json: str = args.src_json
    dst_json: str = args.dst_json
    fjson: TextIO
    with open(src_json, "r") as fjson:
        config: Dict[str, Any] = json.load(fjson, object_pairs_hook=OrderedDict)
    assert not config["do_validation"], "Validation is already enabled!"
    config["do_validation"] = True
    config["logging_config"]["path_to_config"] = "log4cpp.properties.opt"
    fdump: TextIO
    with open(dst_json, "w") as fdump:
        json.dump(config, fdump, indent=4)


if __name__ == "__main__":
    args: argparse.Namespace = parse_arguments()
    main(args)
