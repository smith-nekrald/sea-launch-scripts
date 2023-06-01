#!/usr/bin/env python3
""" Executable script to split logdir into several parts and launch those parts in parallel.  """

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from typing import List
from typing import Dict
from typing import Any
from typing import TextIO

import argparse
import os
import json
import shutil
import copy
import logging

import subprocess as sp
from multiprocessing.pool import ThreadPool

from collections import OrderedDict


DIRECTORIES: List[str] = ['benders', 'dumpfolder', 'ipopt', 'lr', 'dcp', 'gm', 'eval_story']
DEF_SRC_CONFIG_NAME: str = 'algo_config.json'
PASTE_CONFIG_NAME: str = 'algo_config.json'
INPUT_NAME: str = 'input.txt'
SPLIT_FOLDER_NAME: str = 'split'
PROPERTIES_LOG_OPT: str = 'log4cpp.properties.opt'
PROPERTIES_LOG_DBG: str = 'log4cpp.properties.debug'


def fix_path(path: str) -> str:
    """ Converts path string to absolute real path.

    Args:
        path: The original path.

    Returns:
        Converted path.
    """
    path = os.path.abspath(os.path.realpath(os.path.normpath(path)))
    return path


def parse_arguments() -> argparse.Namespace:
    """ Parser CLI arguments.

    Returns:
        Namespace with parsed arguments.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description='Splitting whole set into parts')
    parser.add_argument('set_path', metavar='SRC_SET_DIR', type=str, help='path to dataset')
    parser.add_argument('split_path', metavar='DST_SET_DIR', type=str,
                         help='path where to create split folder')
    parser.add_argument('--log4cpp-configs-path', metavar='LOG_CONF',
                         type=str, default='../system/src/logging',
        help='path to folders with log4cpp.properties.debug and log4cpp.properties.opt')
    parser.add_argument('--job-count', metavar='NJOBS', type=int,
                         default=1, help='amount of parts for split')
    parser.add_argument('--parallel-count', metavar='NPARALLEL', type=int, default=None,
            help='Amount of parallel jobs to run simultaneously.')
    parser.add_argument('--src-config-name', metavar='CONF_TYPE', type=str,
                         default=DEF_SRC_CONFIG_NAME, help='source config name')
    parser.add_argument('--executable', metavar='EXEC', type=str, default = './sea',
                        help='Path to system executable.')
    args: argparse.Namespace = parser.parse_args()
    return args


def start_process(executable: str, config_path: str) -> None:
    """ Starts executable. The launched command is "{executable} {config_path}".

    Args:
        executable: Path to executable file.
        config_path: Path to configuration file.
    """
    item: sp.Popen = sp.Popen([executable, config_path])
    return_code: int = item.wait()
    assert return_code == 0, "Nonzero return code!"


def main(args: argparse.Namespace) -> None:
    """ Entry point. Splits logdir into several parts, and launches executable on
    each of the parts. The amount of parts is args.job_count, the amount of parallel
    launches is args.parallel_count.

    Args:
        args: Namespace with parsed arguments.
    """
    args.set_path = fix_path(args.set_path)
    args.split_path = fix_path(args.split_path)
    args.log4cpp_configs_path = fix_path(args.log4cpp_configs_path)

    path_to_input: str = os.path.join(args.set_path, INPUT_NAME)
    path_to_split: str = os.path.join(args.split_path, SPLIT_FOLDER_NAME)

    path_to_opt_logging_config: str = os.path.join(args.log4cpp_configs_path, PROPERTIES_LOG_OPT)
    path_to_dbg_logging_config: str = os.path.join(args.log4cpp_configs_path, PROPERTIES_LOG_DBG)

    assert os.path.exists(path_to_opt_logging_config), \
            f"No path to opt logging config! {path_to_opt_logging_config}"
    assert os.path.exists(path_to_dbg_logging_config), \
            f"No path to dbg logging config! {path_to_dbg_logging_config}"
    assert os.path.exists(path_to_input), "No input.txt in set_path!"

    market_paths: List[str] = list()
    item: str
    for item in os.listdir(args.set_path):
        if item.startswith("market") and item.endswith("txt"):
            market_paths.append(os.path.join(args.set_path, item))

    assert len(market_paths) >= args.job_count, "More parts than files!"

    # Split original logdir into args.job_count parts.
    if os.path.exists(path_to_split):
        shutil.rmtree(path_to_split)
    os.makedirs(path_to_split)

    fjson: TextIO
    with open(os.path.join(args.set_path, args.src_config_name)) as fjson:
        initial_config: Dict[str, Any] = json.load(fjson, object_pairs_hook=OrderedDict)

    ind: int
    for ind in range(args.job_count):
        ind_split_path: str = os.path.join(path_to_split, str(ind))
        ind_split_path = fix_path(ind_split_path)
        os.makedirs(ind_split_path)
        dirname: str
        for dirname in DIRECTORIES:
            dir_split_path: str = os.path.join(ind_split_path, dirname)
            os.makedirs(dir_split_path)
        new_path_to_input: str = os.path.join(ind_split_path, INPUT_NAME)
        os.symlink(path_to_input, new_path_to_input)
        config_copy: Dict[str, Any] = copy.deepcopy(initial_config)
        config_copy["launch_config"]["dataset_path"] = ind_split_path
        fdump: TextIO
        with open(os.path.join(ind_split_path, PASTE_CONFIG_NAME), "w") as fdump:
            json.dump(config_copy, fdump, indent=4)
        os.symlink(path_to_opt_logging_config,
            os.path.join(ind_split_path, PROPERTIES_LOG_OPT))
        os.symlink(path_to_dbg_logging_config,
            os.path.join(ind_split_path, PROPERTIES_LOG_DBG))

    idx: int; path_to_market: str
    for idx, path_to_market in enumerate(sorted(market_paths)):
        split_ind: int = idx % args.job_count
        split_path: str = os.path.join(path_to_split, str(split_ind))
        file_name: str = os.path.basename(path_to_market)
        new_market_path: str = os.path.join(split_path, file_name)
        os.symlink(path_to_market, new_market_path)

    # Launch via ThreadPool, args.parallel_count launches run in parallel.
    if args.parallel_count is None:
        args.parallel_count = args.job_count
    pool: ThreadPool = ThreadPool(args.parallel_count)
    ind: int
    for ind in range(args.job_count):
        ind_split_path: str = os.path.join(path_to_split, str(ind))
        config_path: str = os.path.join(ind_split_path, PASTE_CONFIG_NAME)
        pool.apply_async(start_process, (args.executable, config_path))
    pool.close()
    pool.join()


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    args: argparse.Namespace = parse_arguments()
    main(args)
