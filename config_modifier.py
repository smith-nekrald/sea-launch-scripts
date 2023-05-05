#!/usr/bin/env python3

import argparse
import os
import sys
import json

def parse_arguments(args):
    parser = argparse.ArgumentParser(description='Modify config.')
    parser.add_argument('src_conf', type=str, help='Source config.')
    parser.add_argument('dst_conf', type=str, help='Destination config.')

    parser.add_argument('--ipopt-solver', default=None, type=str, help='solver to use (mumps|wsmp|ma27|ma57|ma77|ma86|ma97')
    parser.add_argument('--ignore-pairs', nargs='+', default=None, help='pairs to ignore')
    parser.add_argument('--need_memory', action='store_true', help='indicate if memory management is required')
    parser.add_argument('--market-dataset-limit', type=int, default=None, help='max number of market dataset to use')
    parser.add_argument('--ipopt-memory-management', type=str, default=None, help='ipopt memory management(exact|bfgs|sr1)')

    return parser.parse_args()

def main(args):
    with open(args.src_conf) as fsrc:
        config = json.load(fsrc)
    if args.ipopt_solver is not None:
        config["backends_config"]["ipopt_backend_config"]["solver_type"] = args.ipopt_solver
    if args.need_memory:
        config["launch_config"]["need_memory"] = args.need_memory
    if args.ignore_pairs is not None:
        ignored = []
        for joined_pair in args.ignore_pairs:
            spot, allotment = joined_pair.strip().split('@')
            ignored.append({'spot': spot, 'allotment' : allotment})
        config["launch_config"]["ignore_pairs"] = ignored
    if args.market_dataset_limit is not None:
        config["launch_config"]["market_dataset_limit"] = args.market_dataset_limit
    if args.ipopt_memory_management is not None:
        config["backends_config"]["ipopt_backend_config"]["solver_type"] = args.ipopt_memory_management
    with open(args.dst_conf, "w") as fdst:
        json.dump(config, fdst, indent=4)


if __name__ == '__main__':
    args = parse_arguments(sys.argv)
    main(args)
