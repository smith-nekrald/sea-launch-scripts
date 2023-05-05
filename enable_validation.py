#!/usr/bin/env python3
import json
import os
import argparse

from copy import deepcopy
from collections import OrderedDict

def parse_arguments():
    parser = argparse.ArgumentParser(
        description=
            'Enables validation.')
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
    args = parser.parse_args()
    return args

def main(args):
    src_json = args.src_json
    dst_json = args.dst_json
    with open(src_json, "r") as fjson:
        config = json.load(fjson, object_pairs_hook=OrderedDict)
    assert not config["do_validation"]
    config["do_validation"] = True
    config["logging_config"]["path_to_config"] = "log4cpp.properties.opt"
    with open(dst_json, "w") as fdump:
        json.dump(config, fdump, indent=4)

if __name__ == "__main__":
    args = parse_arguments()
    main(args)
