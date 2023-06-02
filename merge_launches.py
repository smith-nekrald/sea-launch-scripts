#!/usr/bin/env python3
""" Executable script to merge results from parts obtained while calling split_and_launch.py.  """

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from typing import Optional
from typing import Dict
from typing import List
from typing import TextIO
from typing import Tuple
from typing import Set
from typing import Union

import argparse
import os
import shutil
import logging

import numpy as np
import scipy.stats as spstats

from collections import defaultdict

from common import setup_logging

SPLIT_FOLDER_NAME: str = 'split'
LONG_FILE: str = 'long_output_file.txt'
SHORT_FILE: str = 'short_output_file.txt'

HYPOTHESIS_BOUND: float = 1.645


class Indexator:
    """ Entity responsible for indexing string-integer pairs.

    Attributes:
         storage: Map from indexed entry to index.
         last_index: Last used index, total number of items in the storage.
    """
    def __init__(self) -> None:
        """ Initialization method. """
        self.storage: Dict[Tuple[str, int], int] = dict()
        self.last_index: int = 0

    def get_index(self, subdir: str, index: int) -> int:
        """ Get index for string-integer pair.

        Args:
            subdir: String component.
            index:  Integral component.

        Returns:
            The index of the entry.
        """
        if (subdir, index) in self.storage:
            return self.storage[(subdir, index)]
        self.storage[(subdir, index)] = self.last_index
        self.last_index += 1
        return self.get_index(subdir, index)


class Statistics:
    """ Statistics that describes each launch on a particular trajectory.

    Attributes:
        spot_estimation: Estimation for spot market profit.
        long_estimation: Estimation for allotment market profit.
        estimation: Estimation for total profit.
        complete_profit: The real profit collected by policy.
        spot_profit: The spot market part of the collected real profit.
        long_profit: The allotment market part of the collected real profit.
        container_profit: The loaded container management part of the collected real profit.
        empty_container_profit: The empty container management part of the collected real profit.
        empty_containers_sum: The amount of empty TEU transportations.
        spot_market_containers: The amount of loaded TEU transportations.
        allotment_market_containers: The amount of loaded TEU transportations.
        spot_bookings: Number of spot market TEU booked during trajectory evaluation.
        allotment_bookings: Number of TEU booked at allotments during trajectory evaluation.
    """
    def __init__(self) -> None:
        """ Initialization method. """
        self.spot_estimation: Optional[float] = None
        self.long_estimation: Optional[float] = None
        self.estimation: Optional[float] = None
        self.complete_profit: Optional[float] = None
        self.spot_profit: Optional[float] = None
        self.long_profit: Optional[float] = None
        self.container_profit: Optional[float] = None
        self.empty_container_profit: Optional[float] = None
        self.empty_containers_sum: Optional[int] = None
        self.spot_market_containers: Optional[int] = None
        self.allotment_market_containers: Optional[int] = None
        self.spot_bookings: Optional[int] = None
        self.allotment_bookings: Optional[int] = None


def parse_arguments() -> argparse.Namespace:
    """ Parses CLI arguments.

    Returns:
        Namespace with parsed arguments.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description='Merging evaluations into single short and long file.')
    parser.add_argument('split_root_path', metavar='SPLIT_DIR', type=str,
        help='Path to data with split folder.')
    args: argparse.Namespace = parser.parse_args()
    return args


def main(args: argparse.Namespace) -> None:
    """ Main entry point. Reads information from split directories and calls corresponding
    functions for aggregation.

    Args:
        args: Namespace with parsed arguments.
    """
    logging.info("Script merge_launches.py. Started main.")
    split_folder_path: str = os.path.join(args.split_root_path, SPLIT_FOLDER_NAME)
    logging.info("Split folder path: " + str(split_folder_path))
    assert os.path.exists(split_folder_path), "Split not found!"

    split_subdirs: List[str] = list()
    subdir: str
    for subdir in os.listdir(split_folder_path):
        subdir_path: str = os.path.join(split_folder_path, subdir)
        split_subdirs.append(subdir_path)
    logging.info("Split subdirs: " + " ".join(split_subdirs))

    if len(split_subdirs) == 1:
        subdir: str = split_subdirs[0]
        long_path: str = os.path.join(subdir, LONG_FILE)
        short_path: str = os.path.join(subdir, SHORT_FILE)
        shutil.move(long_path, os.path.join(args.split_root_path, LONG_FILE))
        shutil.move(short_path, os.path.join(args.split_root_path, SHORT_FILE))
        exit(0)

    indexator: Indexator = Indexator()
    long_data: Dict[str, List[Tuple[int, Statistics, List[str]]]] = defaultdict(list)
    algorithms: Set[str] = set()

    subdir: str
    for subdir in split_subdirs:
        long_path: str = os.path.join(subdir, LONG_FILE)
        algo_name: Optional[str] = None

        last_stats: Optional[Statistics] = None
        last_launch_text: Optional[List[str]] = None
        last_index: Optional[int] = None

        flong: TextIO
        with open(long_path) as flong:
            line: str
            for line in flong:
                splitted: List[str]
                splitted = line.strip().split()
                if line.strip() == "":
                    continue
                if line.startswith("Algorithm"):
                    algo_name = line
                    algorithms.add(algo_name)
                if line.startswith("Launch"):
                    if last_index is not None:
                        long_data[algo_name].append((last_index, last_stats, last_launch_text))
                    last_stats = Statistics()
                    last_launch_text = list()
                    idx_launch: int = int(splitted[1])
                    last_index = indexator.get_index(subdir, idx_launch)
                    splitted[1] = str(last_index)
                    line = " ".join(splitted) + "\n"
                    last_launch_text.append(line)
                if line.startswith("revenue_estimation"):
                    last_launch_text.append(line)
                    last_stats.estimation = float(splitted[2])
                    last_stats.spot_estimation = float(splitted[4])
                    last_stats.long_estimation = float(splitted[7].replace("]",""))
                if line.startswith("complete_profit"):
                    last_launch_text.append(line)
                    last_stats.complete_profit = float(splitted[2])
                if line.startswith("full_profit"):
                    last_launch_text.append(line)
                    last_stats.spot_profit = float(splitted[5])
                    last_stats.long_profit = float(splitted[8])
                    last_stats.container_profit = float(splitted[14])
                    last_stats.empty_container_profit = float(splitted[20])
                    last_stats.empty_containers_sum = int(splitted[23])
                    last_stats.spot_market_containers = int(splitted[26])
                    last_stats.allotment_market_containers = int(splitted[29])
                    last_stats.spot_bookings = int(splitted[32])
                    last_stats.allotment_bookings = int(splitted[35])
                if line.startswith("GeneralStats:"):
                    long_data[algo_name].append((last_index, last_stats, last_launch_text))
                    last_stats = Statistics()
                    last_launch_text = list()
                    last_index = None
                if line.startswith("meanProfit") or line.startswith("meanPercentage"):
                    continue
    logging.info("Length of long_data = {}".format(len(long_data)))
    make_and_write_long(long_data, algorithms, os.path.join(args.split_root_path, LONG_FILE))
    make_and_write_short(long_data, algorithms, os.path.join(args.split_root_path, SHORT_FILE))


def normal_cdf(ratio: float) -> float:
    """ Computes CDF of Normal RV at point.

    Args:
        ratio: The point to compute CDF at.

    Returns:
        The computed NormalCDF(ratio).
    """
    return spstats.norm.cdf(ratio)


def get_algo_profits(algo: str, long_data: Dict[str, List[Tuple[int, Statistics, List[str]]]]
                     ) -> Tuple[Union[List[float], np.array],  Union[List[float], np.array]]:
    """ Extract algorithm evaluated profits and bound estimations from the read data.

    Args:
        algo: Algorithm name to process.
        long_data: The read from split directories data. Maps algorithm name into a list
            of tuples with launch index, launch statistics and string descriptions.

    Returns:
        Tuple with two arrays. The first contains all evaluated algorithm profits, the second
            contains all estimations.
    """
    profits: List[float] = list()
    estimations: List[float] = list()
    idx: int; launch: Tuple[int, Statistics, str]
    for idx, launch in enumerate(long_data[algo]):
        assert launch[0] == idx, "Unexpected numeration!"
        stats: Statistics = launch[1]
        profits.append(stats.complete_profit)
        estimations.append(stats.estimation)
    profit_array: Union[List[float], np.array] = np.array(profits)
    estimations_array: Union[List[float], np.array] = np.array(estimations)
    return profit_array, estimations_array


def make_and_write_short(long_data: Dict[str, List[Tuple[int, Statistics, List[str]]]],
                         algorithms_set: Set[str], path_to_write: str) -> None:
    """ Prepares short output file report. Essentially, aggregated algorithm performance
    and pairwise comparison.

    Args:
        long_data: The data read from split directories.
        algorithms_set: The set of known and evaluated algorithms.
        path_to_write: Path to write the output file.
    """
    algorithms: List[str] = list(algorithms_set)
    fshort: TextIO
    with open(path_to_write, "w") as fshort:
        idx: int; lhs_algo: str
        for idx, lhs_algo in enumerate(algorithms):
            idy: int; rhs_algo: str
            for idy, rhs_algo in enumerate(algorithms):
                if idx >= idy:
                    continue
                always_positive: bool = True
                always_negative: bool = True

                lhs_short_name: str = lhs_algo.strip().split()[1]
                rhs_short_name: str = rhs_algo.strip().split()[1]

                lhs_profits: Union[np.array, List[float]]
                rhs_profits: Union[np.array, List[float]]
                lhs_estimations: Union[np.array, List[float]]
                rhs_estimations: Union[np.array, List[float]]
                lhs_profits, lhs_estimations = get_algo_profits(lhs_algo, long_data)
                rhs_profits, rhs_estimations = get_algo_profits(rhs_algo, long_data)

                if not (lhs_estimations == rhs_estimations).all():
                    logging.warning("Unequal estimations!")
                estimations: Union[np.array, List[float]] = lhs_estimations
                profit_diff: Union[np.array, List[float]] = lhs_profits - rhs_profits

                always_positive = always_positive and np.all(profit_diff >= 0)
                always_negative = always_negative and np.all(profit_diff <= 0)

                relative: Union[List[float], np.array] = np.abs(profit_diff / estimations)

                data_size: float = float(len(profit_diff))
                diff_mean: float = float(np.mean(profit_diff))
                diff_std:float = float(np.std(profit_diff))

                DIFF_STD_EPS: float = 1e-7
                if diff_std < DIFF_STD_EPS:
                    diff_std = DIFF_STD_EPS

                diff_ratio: float = diff_mean / diff_std * (data_size**0.5)
                confidence: float = normal_cdf(np.abs(diff_ratio))

                test_lhs_best: float = diff_mean - HYPOTHESIS_BOUND * diff_std / (data_size**0.5)
                test_rhs_best: float = diff_mean + HYPOTHESIS_BOUND * diff_std / (data_size**0.5)

                max_abs_relative: float = float(np.max(relative))
                REL_EPS: float = 1e-2

                fshort.write(f"{lhs_short_name} vs {rhs_short_name}\n")
                fshort.write(f"alwaysNegative (lhs < rhs): {str(always_negative).lower()}\n")
                fshort.write(f"alwaysPositive (lhs > rhs): {str(always_positive).lower()}\n")
                fshort.write(f"meanDiff = {diff_mean}\n")
                fshort.write(f"stdDiff = {diff_std}\n")

                fshort.write(f"MAX_ABSOLUTE_RELATIVE: {max_abs_relative} ")
                if_parity: bool = max_abs_relative < REL_EPS
                fshort.write(f"parity_by_relative_error: {str(if_parity).lower()}\n")

                EPS: float = 1e-1
                if diff_ratio > EPS:
                    fshort.write(f"CONFIDENCE: {lhs_short_name} wins {rhs_short_name}")
                elif -diff_ratio > EPS:
                    fshort.write(f"CONFIDENCE: {rhs_short_name} wins {lhs_short_name}")
                else:
                    fshort.write(f"CONFIDENCE: {rhs_short_name} equals {lhs_short_name}")

                fshort.write(f" with confidence {confidence * 100.0}\n")
                fshort.write(f"testFirstBest = {test_lhs_best}\n")
                fshort.write(f"testSecondBest = {test_rhs_best}\n")

                decision_line: str
                if test_lhs_best > 0:
                    decision_line = " > (is_better_than) "
                elif test_rhs_best < 0:
                    decision_line = " < (is_worse_than) "
                else:
                    decision_line = " ? (uncertain_testing) "
                fshort.write(f"{lhs_short_name} {decision_line} {rhs_short_name}\n")


def make_and_write_long(long_data: Dict[str, List[Tuple[int, Statistics, List[str]]]],
                        algorithms: Set[str], path_to_write: str) -> None:
    """ Prepares long output file report. Essentially, for each algorithm and launch,
    writes to file statistics and aggregated information.

    Args:
        long_data: The data read from parts of the split.
        algorithms: The set with known and evaluated algorithms.
        path_to_write: Path to write the output.
    """
    flong: TextIO
    with open(path_to_write, "w") as flong:
        algo: str
        for algo in algorithms:
            profits: List[float] = list()
            percentages: List[float] = list()

            flong.write(algo)
            flong.write("\n")
            launch: Tuple[int, Statistics, List[str]]
            for launch in long_data[algo]:
                line: str
                for line in launch[2]:
                    flong.write(line)
                flong.write("\n")
                stats: Statistics = launch[1]
                profits.append(stats.complete_profit)
                percentages.append(stats.complete_profit / stats.estimation)

            profit_mean: float = float(np.mean(profits))
            profit_std: float = float(np.std(profits))

            percent_mean: float = float(np.mean(percentages))
            percent_std: float = float(np.std(percentages))

            flong.write("GeneralStats:\n")
            flong.write(f"meanProfit = {profit_mean} stdProfit = {profit_std}\n")
            flong.write(f"meanPercentage = {percent_mean} stdPercentage = {percent_std}\n\n")


if __name__ == "__main__":
    args: argparse.Namespace = parse_arguments()
    path_to_log: str = os.path.join(args.split_root_path, "merge_launches.log")
    setup_logging(path_to_log)
    main(args)

