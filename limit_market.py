#!/usr/bin/env python3
import json
import argparse

from collections import OrderedDict

def parse_arguments():
    parser = argparse.ArgumentParser(
        description=
            'Limits amount of market datasets.')
    parser.add_argument(
            '--src-json', metavar='SRC',
            required=True,
            type=str,
            help='path to initial json config')
    parser.add_argument(
            '--dst-json', metavar='DST',
            required=True,
            type=str,
            help='path to final json config')
    parser.add_argument(
            '--limit-market', metavar='NMARKET',
            default=1,
            type=int,
            help='limit on the amount of market sets to consider')
    args = parser.parse_args()
    return args

def main(args):
    src_json = args.src_json
    dst_json = args.dst_json
    with open(src_json, "r") as fjson:
        config = json.load(fjson, object_pairs_hook=OrderedDict)
    config["launch_config"]["market_dataset_limit"] = min(args.limit_market, config["launch_config"]["market_dataset_limit"])
    with open(dst_json, "w") as fdump:
        json.dump(config, fdump, indent=4)

if __name__ == "__main__":
    args = parse_arguments()
    main(args)
