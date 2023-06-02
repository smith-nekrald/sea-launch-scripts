#!/usr/bin/env python3
""" Executable script for providing datasets with launch configurations. """

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from typing import Dict
from typing import Any
from typing import TextIO
from typing import Tuple
from typing import List
from typing import Optional

import argparse
import json
import os
from copy import deepcopy

from collections import OrderedDict


def parse_arguments() -> argparse.Namespace:
    """ Defines and parses CLI arguments.

    Returns:
        Namespace with parsed arguments.
    """
    description: str = "Supplies test datasets with configurations."
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description)
    parser.add_argument("--datadir", default="../experiment/datasets/",
                        help='Root directory with already generated test datasets.')
    parser.add_argument("--config-base", default="../system/src/conf/example-config.json",
                        help='Path to the pre-filled config to modify.')
    parser.add_argument("--calibrate", default=False, action='store_true',
                        help='Configure for calibration. Fluid approximation and one sample.')
    args: argparse.Namespace = parser.parse_args()
    return args


def extract_port_vessel_counts(dir_name: str) -> Tuple[int, int]:
    """ Extracts the number of ports and vessels from directory name.

    Args:
        dir_name: The name of the directory with dataset configuration.

    Returns:
        Pair with two numbers. The first is the number of ports,
            the second is the number of vessels.
    """
    description: List[str] = dir_name.split("_")
    port_count: Optional[int] = None
    vessel_count: Optional[int] = None

    idx: int; item: str
    for idx, item in enumerate(description):
        if item == "ports":
            port_count = int(description[idx + 1])
        if item == "vessels":
            vessel_count = int(description[idx + 1])
    return port_count, vessel_count


def perform_common_configuration(initial_config: Dict[str, Any], dir_name: str,
        direct_path: str, calibrate: bool) -> Dict[str, Any]:
    """ Common modifications for the experiment configuration.

    Args:
        initial_config: The config to modify.
        dir_name: The name of the dataset directory.
        direct_path: Full path to the dataset.
        calibrate: Whether calibration mode is enabled.
            Calibration is ipopt-only.

    Returns:
        Updated initial_config configuration.
    """
    config_copy: Dict[str, Any] = deepcopy(initial_config)
    backends_config: Dict[str, Any] = config_copy["backends_config"]

    ipopt_backend: Dict[str, Any] = backends_config["ipopt_backend_config"]
    lr_backend: Dict[str, Any] = backends_config["lr_backend_config"]

    # Those two approaches are relevant for small scale only,
    # and therefore not considered in the experiments.
    del backends_config["benders_backend_config"]
    del backends_config["det_cut_plane_backend_config"]

    ipopt_backend["path_prefix"] = "ipopt/"

    launch_config = config_copy["launch_config"]
    launch_config["dataset_path"] = os.path.abspath(direct_path)
    launch_config["long_output_file"] = "long_output_file.txt"
    launch_config["short_output_file"] = "short_output_file.txt"
    launch_config["dump_folder"] = "dumpfolder"

    port_count: int; vessel_count: int
    port_count, vessel_count = extract_port_vessel_counts(dir_name)

    # Selecting set of tests according to dataset size.

    strategy_config = config_copy["strategy_config"]
    spot_strategy = strategy_config["spot_strategy_config"]
    del spot_strategy['hybrid_strategy_config']
    allotment_strategy = strategy_config["allotment_strategy_config"]
    del allotment_strategy["benders_strategy_config"]
    del allotment_strategy["det_cut_plane_strategy_config"]

    # Recommended by default at HSL website.
    ipopt_backend["solver_type"] = "ma97"

    if 'maersk' in dir_name:
        ipopt_backend["solver_type"] = "ma57"

    # Part of the operations are performed on disk.
    if port_count + vessel_count >= 20:
        ipopt_backend["solver_type"] = "ma86"

    # All operations are performed on disk.
    if port_count > 20 or vessel_count > 20:
        ipopt_backend["solver_type"] = "ma77"
        spot_strategy["lr_strategy_config"]["do_hard_update"] = False

    # Additional simplifications for artificial tests.
    if ('artificial' in dir_name) or ('maersk' in dir_name):
        if 'linear' in dir_name:
            lr_backend["max_capacity_cost"] = 5e6
            if 'maersk' in dir_name:
                lr_backend["max_capacity_cost"] = 1e7

    launch_config["allotment_strategies"] = ["ipopt"]
    launch_config["spot_strategies"] = ["ipopt"]

    if not calibrate:
        launch_config["spot_strategies"].append("lr")

    return config_copy


def configure_for_debug(config_copy: Dict[str, Any]) -> None:
    """ Debug-specific configuration.

    Args:
        config_copy: The copy of config to update.
    """
    config_copy["logging_config"]["path_to_config"] = "log4cpp.properties.debug"
    launch_config: Dict[str, Any] = config_copy["launch_config"]
    launch_config["launch_mode"] = "debug"
    launch_config["market_dataset_limit"] = 1

    strategy_config: Dict[str, Any] = config_copy["strategy_config"]
    spot_strategy: Dict[str, Any] = strategy_config["spot_strategy_config"]
    spot_strategy["lr_strategy_config"]["do_hard_update"] = False


def configure_for_release(config_copy: Dict[str, Any], dir_name: str, calibrate: bool) -> None:
    """ Release-specific configuration.

    Args:
        config_copy: Config to update.
        dir_name: The name of the dataset directory.
        calibrate: If true, applies simplification for calibration. Calibration is
            ipopt-only, with only one market dataset and wide update interval.
    """
    strategy_config: Dict[str, Any] = config_copy["strategy_config"]
    spot_config: Dict[str, Any] = strategy_config["spot_strategy_config"]
    lr_strategy_config: Dict[str, Any] = spot_config['lr_strategy_config']
    lr_strategy_config["do_hard_update"] = True

    launch_config: Dict[str, Any] = config_copy["launch_config"]
    ipopt_backend: Dict[str, Any] = config_copy["backends_config"]["ipopt_backend_config"]
    lr_backend: Dict[str, Any] = config_copy["backends_config"]["lr_backend_config"]

    config_copy["logging_config"][ "path_to_config"] = "log4cpp.properties.opt"

    launch_config["launch_mode"] = "opt"
    launch_config["market_dataset_limit"] = 25

    ipopt_backend["file_print_level"] = 5
    ipopt_backend["print_level"] = 0
    lr_backend["clp_log_level"] = 0

    lr_backend["optimization_algo"] = "gm"
    lr_backend["init_strategy"] = "uniform"
    lr_backend["gm_params"]["algo_inside"] = "ufgm"
    lr_backend["max_subgradient_iterations"] = 401

    port_count: int; vessel_count: int
    port_count, vessel_count = extract_port_vessel_counts(dir_name)

    if "maersk" in dir_name:
        spot_config["update_interval"] = 70
        ipopt_backend["print_level"] = 2
        if vessel_count <= 4:
            launch_config["market_dataset_limit"] = 12
            lr_strategy_config["soft_update_interval"] = 7
        elif vessel_count >= 5:
            launch_config["market_dataset_limit"] = 1
            lr_strategy_config["soft_update_interval"] = 14

    if "20_vessels_36" in dir_name:
        launch_config["market_dataset_limit"] = 1
        spot_config["update_interval"] = 182
        ipopt_backend["print_level"] = 2

    if calibrate:
        launch_config["market_dataset_limit"] = 1
        spot_config["update_interval"] = max(105, spot_config["update_interval"])


def main(args: argparse.Namespace) -> None:
    """ Executable script entry point. Calls functions for updating config and then
    writes the config according to CLI arguments.

    Args:
        args: Namespace with parsed CLI arguments.
    """
    file_json: TextIO
    with open(args.config_base, "r") as file_json:
        # noinspection PyTypeChecker
        initial_config: Dict[str, Any] = json.load(file_json, object_pairs_hook=OrderedDict)

    dir_name: str
    for dir_name in os.listdir(args.datadir):
        direct_path: str = os.path.join(args.datadir, dir_name)
        if os.path.isdir(direct_path):
            config_base: Dict[str, Any] = perform_common_configuration(
                    initial_config, dir_name, direct_path, args.calibrate)

            configure_for_release(config_base, dir_name, args.calibrate)
            fdump: TextIO
            with open(os.path.join(direct_path, "algo_config.json"), "w") as fdump:
                json.dump(config_base, fdump, indent=4)

            configure_for_debug(config_base)
            fdump: TextIO
            with open(os.path.join(direct_path, "algo_config_debug.json"), "w") as fdump:
                json.dump(config_base, fdump, indent=4)


if __name__ == '__main__':
    args: argparse.Namespace = parse_arguments()
    main(args)
