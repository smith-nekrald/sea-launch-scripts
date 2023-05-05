#!/usr/bin/env python3

import argparse
import os
import shutil
import logging

import numpy as np
import scipy.stats as spstats

from collections import defaultdict


SPLIT_FOLDER_NAME: str = 'split'
LONG_FILE: str = 'long_output_file.txt'
SHORT_FILE: str = 'short_output_file.txt'

HYPOTHESIS_BOUND: float = 1.645


class Indexator(object):

    def __init__(self):
        self.storage = {}
        self.last_index = 0

    def get_index(self, subdir, index):
        if (subdir, index) in self.storage:
            return self.storage[(subdir, index)]
        self.storage[(subdir, index)] = self.last_index
        self.last_index += 1
        return self.get_index(subdir, index)


class Statistics(object):
    def __init__(self):
        self.spot_estimation = None
        self.long_estimation = None
        self.estimation = None
        self.complete_profit = None
        self.spot_profit = None
        self.long_profit = None
        self.container_profit = None
        self.empty_container_profit = None
        self.empty_containers_sum = None
        self.spot_market_containers = None
        self.allotment_market_containers = None
        self.spot_bookings = None
        self.allotment_bookings = None


def parse_arguments():
    parser = argparse.ArgumentParser(description=
        'Merging evaluations into single short and long file.')
    parser.add_argument('split_root_path', metavar='SPLIT_DIR', type=str,
        help='path to data with split folder')
    args = parser.parse_args()
    return args


def main(args):
    logging.info("Entered main")
    split_folder_path = os.path.join(args.split_root_path, SPLIT_FOLDER_NAME)
    logging.info("Split folder path: " + str(split_folder_path))
    assert os.path.exists(split_folder_path), "Split not found!"
    split_subdirs = []
    for subdir in os.listdir(split_folder_path):
        subdir_path = os.path.join(split_folder_path, subdir)
        split_subdirs.append(subdir_path)
    logging.info("Split subdirs: " + " ".join(split_subdirs))
    if len(split_subdirs) == 1:
        subdir = split_subdirs[0]
        long_path = os.path.join(subdir, LONG_FILE)
        short_path = os.path.join(subdir, SHORT_FILE)
        shutil.move(long_path, os.path.join(
            args.split_root_path, LONG_FILE))
        shutil.move(short_path, os.path.join(
            args.split_root_path, SHORT_FILE))
        quit(0)

    indexator = Indexator()
    long_data = defaultdict(list)
    algorithms = set()

    for subdir in split_subdirs:
        long_path = os.path.join(subdir, LONG_FILE)

        algo_name = None

        last_stats = None
        last_launch_text = None
        last_index = None

        with open(long_path) as flong:
            for line in flong:
                splitted = line.strip().split()
                if line.strip() == "":
                    continue
                if line.startswith("Algorithm"):
                    algo_name = line
                    algorithms.add(algo_name)

                if line.startswith("Launch"):
                    if last_index is not None:
                        long_data[algo_name].append((last_index,
                            last_stats, last_launch_text))

                    last_stats = Statistics()
                    last_launch_text = []
                    last_index = None

                    idx_launch = int(splitted[1])
                    last_index = indexator.get_index(
                        subdir, idx_launch)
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
                    last_stats.empty_container_profit = float(
                            splitted[20])
                    last_stats.empty_containers_sum = int(
                            splitted[23])
                    last_stats.spot_market_containers = int(
                            splitted[26])
                    last_stats.allotment_market_containers = int(
                            splitted[29])
                    last_stats.spot_bookings = int(splitted[32])
                    last_stats.allotment_bookings = int(splitted[35])
                if line.startswith("GeneralStats:"):
                    long_data[algo_name].append((last_index,
                            last_stats, last_launch_text))
                    last_stats = Statistics()
                    last_launch_text = []
                    last_index = None
                if line.startswith("meanProfit"):
                    continue
                if line.startswith("meanPercentage"):
                    continue
    logging.info("Length of long_data = {}".format(len(long_data)))
    make_and_write_long(long_data, algorithms,
            os.path.join(args.split_root_path, LONG_FILE))
    make_and_write_short(long_data, algorithms,
            os.path.join(args.split_root_path, SHORT_FILE))


def normal_cdf(ratio):
    return spstats.norm.cdf(ratio)


def get_algo_profits(algo, long_data):
    profits = []
    estimations = []
    for idx, launch in enumerate(long_data[algo]):
        assert launch[0] == idx, "Unexpected numeration!"
        stats = launch[1]
        profits.append(stats.complete_profit)
        estimations.append(stats.estimation)
    return np.array(profits), np.array(estimations)


def make_and_write_short(long_data, algorithms, path_to_write):
    algorithms = list(algorithms)
    with open(path_to_write, "w") as fshort:
        for idx, lhs_algo in enumerate(algorithms):
            for idy, rhs_algo in enumerate(algorithms):
                if idx >= idy:
                    continue
                always_positive = True
                always_negative = True

                lhs_short_name = lhs_algo.strip().split()[1]
                rhs_short_name = rhs_algo.strip().split()[1]
                lhs_profits, lhs_estimations = get_algo_profits(
                        lhs_algo, long_data)
                rhs_profits, rhs_estimations = get_algo_profits(
                        rhs_algo, long_data)
                if not (lhs_estimations == rhs_estimations).all():
                    logging.warn("Unequal estimations!")
                estimations = lhs_estimations
                profit_diff = lhs_profits - rhs_profits

                always_positive = always_positive and np.all(
                        profit_diff >= 0)
                always_negative = always_negative and np.all(
                        profit_diff <= 0)

                relative = np.abs(profit_diff / estimations)

                data_size = float(len(profit_diff))
                diff_mean = np.mean(profit_diff)
                diff_std = np.std(profit_diff)

                if diff_std < 1e-7:
                    diff_std = 1e-7

                diff_ratio = diff_mean / diff_std * (data_size**0.5)
                confidence = normal_cdf(np.abs(diff_ratio))

                test_lhs_best = diff_mean - \
                        HYPOTHESIS_BOUND * diff_std / (data_size**0.5)
                test_rhs_best = diff_mean + \
                        HYPOTHESIS_BOUND * diff_std / (data_size**0.5)

                max_abs_relative = np.max(relative)
                REL_EPS = 1e-2

                fshort.write("{} vs {}\n".format(lhs_short_name,
                    rhs_short_name))
                fshort.write(
                        "alwaysNegative (lhs < rhs): {}\n".format(
                            str(always_negative).lower()))
                fshort.write(
                        "alwaysNegative (lhs > rhs): {}\n".format(
                            str(always_positive).lower()))
                fshort.write(
                        "meanDiff = {}\n".format(diff_mean))
                fshort.write(
                        "stdDiff = {}\n".format(diff_std))

                fshort.write("MAX_ABSOLUTE_RELATIVE: {} ".format(
                    max_abs_relative))
                fshort.write("parity_by_relative_error: {}\n".format(
                    str(max_abs_relative < REL_EPS).lower()))

                EPS = 1e-1

                if diff_ratio > EPS:
                    fshort.write("CONFIDENCE: {} wins {}".format(
                        lhs_short_name, rhs_short_name))
                elif -diff_ratio > EPS:
                    fshort.write("CONFIDENCE: {} wins {}".format(
                        rhs_short_name, lhs_short_name))
                else:
                    fshort.write("CONFIDENCE: {} equals {}".format(
                        rhs_short_name, lhs_short_name))

                fshort.write(" with confidence {}\n".format(
                        confidence * 100.0))

                fshort.write("testFirstBest = {}\n".format(
                    test_lhs_best))

                fshort.write("testSecondBest = {}\n".format(
                    test_rhs_best))

                decision_line = None
                if test_lhs_best > 0:
                    decision_line = " > (is_better_than) "
                elif test_rhs_best < 0:
                    decision_line = " < (is_worse_than) "
                else:
                    decision_line = " ? (uncertain_testing) "

                fshort.write("{} {} {}\n".format(
                    lhs_short_name, decision_line, rhs_short_name))


def make_and_write_long(long_data, algorithms, path_to_write):
    with open(path_to_write, "w") as flong:
        for algo in algorithms:
            profits = []
            percentages = []

            flong.write(algo)
            flong.write("\n")
            for launch in long_data[algo]:
                for line in launch[2]:
                    flong.write(line)
                flong.write("\n")
                stats = launch[1]
                profits.append(stats.complete_profit)
                percentages.append(stats.complete_profit /
                        stats.estimation)

            profit_mean = np.mean(profits)
            profit_std = np.std(profits)

            percent_mean = np.mean(percentages)
            percent_std = np.std(percentages)

            flong.write("GeneralStats:\n")
            flong.write("meanProfit = {} stdProfit = {}\n".format(
                profit_mean, profit_std))

            flong.write(
                "meanPercentage = {} stdPercentage = {}\n\n".format(
                    percent_mean, percent_std))


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    args = parse_arguments()
    main(args)

