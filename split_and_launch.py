#!/usr/bin/env python3

import argparse
import os
import json
import shutil
import copy

import subprocess as sp

from collections import OrderedDict


DIRECTORIES = ['benders', 'dumpfolder', 'ipopt', 'lr', 'dcp', 'gm', 'eval_story']
DEF_SRC_CONFIG_NAME = 'algo_config.json'
PASTE_CONFIG_NAME = 'algo_config.json'
INPUT_NAME = 'input.txt'
SPLIT_FOLDER_NAME = 'split'
PROPERTIES_LOG_OPT = 'log4cpp.properties.opt'
PROPERTIES_LOG_DBG = 'log4cpp.properties.debug'


def fix_path(path):
    path = os.path.abspath(os.path.realpath(os.path.normpath(path)))
    return path


def parse_arguments():
    parser = argparse.ArgumentParser(description='Splitting whole set into parts')
    parser.add_argument('set_path', metavar='SRC_SET_DIR', type=str, help='path to dataset')
    parser.add_argument( 'split_path', metavar='DST_SET_DIR', type=str,
        help='path where to create split folder')
    parser.add_argument( '--log4cpp-configs-path', metavar='LOG_CONF', type=str,
        default='../system/src/logging',
        help='path to folders with log4cpp.properties.debug and log4cpp.properties.opt')
    parser.add_argument( '--job-count', metavar='NJOBS', type=int, default=1,
        help='amount of parts for split')
    parser.add_argument( '--src-config-name', metavar='CONF_TYPE', type=str,
        default=DEF_SRC_CONFIG_NAME, help='source config name')
    parser.add_argument('--executable', metavar='EXEC', type=str,
            default = './sea', help='Path to system executable.')
    args = parser.parse_args()
    return args


def main(args):
    args.set_path = fix_path(args.set_path)
    args.split_path = fix_path(args.split_path)
    args.log4cpp_configs_path = fix_path(args.log4cpp_configs_path)

    path_to_input = os.path.join(args.set_path, INPUT_NAME)
    path_to_split = os.path.join(args.split_path, SPLIT_FOLDER_NAME)

    path_to_opt_logging_config = os.path.join(args.log4cpp_configs_path, PROPERTIES_LOG_OPT)
    path_to_dbg_logging_config = os.path.join(args.log4cpp_configs_path, PROPERTIES_LOG_DBG)

    assert os.path.exists(path_to_opt_logging_config), \
            f"No path to opt logging config! {path_to_opt_logging_config}"
    assert os.path.exists(path_to_dbg_logging_config), \
            f"No path to dbg logging config! {path_to_dbg_logging_config}"

    assert os.path.exists(path_to_input), "No input.txt in set_path!"

    market_paths = []
    for item in os.listdir(args.set_path):
        if item.startswith("market") and item.endswith("txt"):
            market_paths.append(os.path.join(args.set_path, item))

    assert len(market_paths) >= args.job_count, "More parts than files!"

    if os.path.exists(path_to_split):
        shutil.rmtree(path_to_split)

    os.makedirs(path_to_split)

    with open(os.path.join(args.set_path, args.src_config_name)) as fjson:
        initial_config = json.load(fjson, object_pairs_hook=OrderedDict)

    for ind in range(args.job_count):
        ind_split_path = os.path.join(path_to_split, str(ind))
        ind_split_path = fix_path(ind_split_path)
        os.makedirs(ind_split_path)
        for dirname in DIRECTORIES:
            dir_split_path = os.path.join(ind_split_path, dirname)
            os.makedirs(dir_split_path)
        new_path_to_input = os.path.join(ind_split_path, INPUT_NAME)
        os.symlink(path_to_input, new_path_to_input)
        config_copy = copy.deepcopy(initial_config)
        config_copy["launch_config"]["dataset_path"] = ind_split_path
        with open(os.path.join(ind_split_path, PASTE_CONFIG_NAME), "w") as fdump:
            json.dump(config_copy, fdump, indent=4)
        os.symlink(path_to_opt_logging_config,
            os.path.join(ind_split_path, PROPERTIES_LOG_OPT))
        os.symlink(path_to_dbg_logging_config,
            os.path.join(ind_split_path, PROPERTIES_LOG_DBG))

    for idx, path_to_market in enumerate(sorted(market_paths)):
        split_ind = idx % args.job_count
        split_path = os.path.join(path_to_split, str(split_ind))
        file_name = os.path.basename(path_to_market)
        new_market_path = os.path.join(split_path, file_name)
        os.symlink(path_to_market, new_market_path)

    processes = []

    for ind in range(args.job_count):
        ind_split_path = os.path.join(path_to_split, str(ind))
        config_path = os.path.join(ind_split_path, PASTE_CONFIG_NAME)
        item = sp.Popen([args.executable, config_path])
        processes.append(item)

    for item in processes:
        return_code = item.wait()
        assert return_code == 0, "Nonzero return code!"


if __name__ == "__main__":
    args = parse_arguments()
    main(args)

