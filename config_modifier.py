#!/usr/bin/env python3
""" Executable script to modify launch configuration. Allows to modify Ipopt solver,
to ignore several spot-allotment pairs, to set market dataset limit, and to specify tweaks
for effective RAM management.
"""

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from typing import TextIO
from typing import Dict
from typing import Any
from typing import List

import argparse
import json


def parse_arguments() -> argparse.Namespace:
    """ Defines and parses CLI arguments.

    Returns:
        Namespace with parsed arguments.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description='Modify config.')
    parser.add_argument('src_conf', type=str, help='Source config.')
    parser.add_argument('dst_conf', type=str, help='Destination config.')
    parser.add_argument('--ipopt-solver', default=None, type=str,
                        help='solver to use (mumps|wsmp|ma27|ma57|ma77|ma86|ma97')
    parser.add_argument('--ignore-pairs', nargs='+', default=None, help='pairs to ignore')
    parser.add_argument('--need_memory', action='store_true',
                        help='indicate if memory management is required')
    parser.add_argument('--market-dataset-limit', type=int, default=None,
                        help='max number of market dataset to use')
    parser.add_argument('--ipopt-memory-management', type=str, default=None,
                        help='ipopt memory management(exact|bfgs|sr1)')
    return parser.parse_args()


def main(args: argparse.Namespace) -> None:
    """ Entry point. Modifies config subject to the way requested in CLI arguments.

    Args:
        args: Namespace with CLI arguments.
    """
    fsrc: TextIO
    with open(args.src_conf) as fsrc:
        config: Dict[str, Any] = json.load(fsrc)
    backends_config: Dict[str, Any] = config['backends_config']
    launch_config: Dict[str, Any] = config["launch_config"]
    if args.ipopt_solver is not None:
        backends_config["ipopt_backend_config"]["solver_type"] = args.ipopt_solver
    if args.need_memory:
        launch_config["need_memory"] = args.need_memory
    if args.ignore_pairs is not None:
        ignored: List[Dict[str, str]] = list()
        joined_pair: str
        for joined_pair in args.ignore_pairs:
            spot: str; allotment: str
            spot, allotment = joined_pair.strip().split('@')
            ignored.append({'spot': spot, 'allotment': allotment})
        launch_config["ignore_pairs"] = ignored
    if args.market_dataset_limit is not None:
        launch_config["market_dataset_limit"] = args.market_dataset_limit
    if args.ipopt_memory_management is not None:
        backends_config["ipopt_backend_config"]["solver_type"] = args.ipopt_memory_management
    fdst: TextIO
    with open(args.dst_conf, "w") as fdst:
        json.dump(config, fdst, indent=4)


if __name__ == '__main__':
    args: argparse.Namespace = parse_arguments()
    main(args)
