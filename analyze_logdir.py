#!/usr/bin/env python3
""" Executable script for analyzing short_ouput_file.txt and long_output_file.txt.
Checks that no anomalies are present (e.g. negative profit) and defines the best
allotment strategy for a fixed spot strategy, and the best spot strategy for a fixed
allotment strategy.
"""

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from common import setup_logging

from typing import List
from typing import TextIO
from typing import Optional
from typing import Tuple
from typing import Set

import os
import argparse
import logging

long_file_name: str = "long_output_file.txt"
short_file_name: str = "short_output_file.txt"


def analyze_long(path_to_long: str) -> None:
    """ Performance analysis around each particular evaluation
    measurement in long_output_file.txt.

    Args:
        path_to_long: Path to long_output_file.txt
    """
    file_long: TextIO
    with open(path_to_long, "r") as file_long:
        empty_containers_algo: Optional[int] = None
        current_algo: str; set_id: int; line: str; revenue_estimation: float
        for line in file_long:
            tokens: List[str] = line.strip().split()
            if line.startswith("Algorithm: "):
                if empty_containers_algo is not None:
                    logging.info(
                        f"Algorithm {current_algo} used {empty_containers_algo} empty containers.")
                current_algo = line
                empty_containers_algo = 0
            elif line.startswith("Launch: "):
                set_id = int(line.strip().split()[-1])
            elif line.startswith("complete_profit"):
                current_profit: float = float(line.strip().split()[-1])
                if current_profit < 0:
                    logging.error(f"Algorithm {current_algo}, set {set_id}, profit is negative.")
                if current_profit > revenue_estimation:
                    logging.error("Profit exceeds revenue_estimation.")
                    logging.error(f"Algorithm: {current_algo}, set_id: {set_id}")
            elif line.startswith("revenue_estimation"):
                tokens = line.strip().split()
                revenue_estimation = float(tokens[2])
            elif line.startswith("full_profit"):
                spot_profit: float = float(tokens[5])
                allotment_profit: float = float(tokens[8])
                empty_count: int = int(tokens[23])
                empty_containers_algo += empty_count
                if spot_profit < 0:
                    logging.warning("Spot profit is negative.")
                    logging.warning(f"Algorithm: {current_algo}, set_id: {set_id}.")
                if allotment_profit < 0:
                    logging.warning("Allotment profit is negative.")
                    logging.warning(f"Algorithm: {current_algo}, set_id: {set_id}.")


def extract_spot_allotment(algo_name: str) -> Tuple[str, str]:
    """ Extracts spot-allotment pair from algorithm name.

    Args:
        algo_name: The full name of the algorithm.

    Returns:
        Pair with two entries. The first entry is allotment strategy
            name, the second is the spot strategy name.
    """
    informative: str = algo_name.split(":")[1]
    informative = informative.replace("<", "")
    informative = informative.replace(">", "")
    parts: List[str] = informative.split(",")
    allotment: str = parts[0]
    spot: str = parts[1]
    return allotment, spot


def analyze_short(path_to_short: str) -> None:
    """ Performance analysis around short_output_file.txt.
    Finds best spot strategy for fixed allotment strategy, and best allotment strategy
    for fixed spot strategy.

    Args:
        path_to_short: Path to short_output_file.txt
    """
    file_short: TextIO
    with open(path_to_short, "r") as file_short:
        win_pairs: List[Tuple[Tuple[str, str], Tuple[str, str]]] = list()
        uncertain_pairs: List[Tuple[Tuple[str, str], Tuple[str, str]]] = list()

        spot_set: Set[str] = set()
        allotment_set: Set[str] = set()

        line: str
        for line in file_short:
            tokens: List[str]
            tokens = line.strip().split()
            if len(tokens) == 0:
                continue
            if ((tokens[0].startswith("StrategicAlgorithm")
                        or tokens[0].startswith("Algorithm"))
                    and (tokens[2].startswith("StrategicAlgorithm")
                        or tokens[2].startswith("Algorithm"))
                    and tokens[1] == "vs"):

                lhs_token: str = tokens[0]
                rhs_token: str = tokens[2]
                lng: str; spt: str

                lng, spt = extract_spot_allotment(lhs_token)
                allotment_set.add(lng)
                spot_set.add(spt)
                lng, spt = extract_spot_allotment(rhs_token)
                allotment_set.add(lng)
                spot_set.add(spt)

            if ((tokens[0].startswith("StrategicAlgorithm") or tokens[0].startswith("Algorithm"))
                    and tokens[1] != "vs"):
                assert lhs_token == tokens[0]
                assert rhs_token == tokens[-1]

                lhs_pair: Tuple[str, str] = extract_spot_allotment(lhs_token)
                rhs_pair: Tuple[str, str] = extract_spot_allotment(rhs_token)

                if "(uncertain_testing)" in tokens:
                    uncertain_pairs.append((lhs_pair, rhs_pair))
                if "(is_worse_than)" in tokens:
                    win_pairs.append((rhs_pair, lhs_pair))
                if "(is_better_than)" in tokens:
                    win_pairs.append((lhs_pair, rhs_pair))

        fixed_spot: str
        for fixed_spot in spot_set:
            subwin_pairs: List[Tuple[str, str]] = list()
            can_decide: bool = True

            item: Tuple[Tuple[str, str], Tuple[str, str]]
            for item in uncertain_pairs:
                if fixed_spot == item[1][1] and item[0][1] == fixed_spot:
                    can_decide = False

            item: Tuple[Tuple[str, str], Tuple[str, str]]
            for item in win_pairs:
                if fixed_spot == item[1][1] and item[0][1] == fixed_spot:
                    subwin_pairs.append((item[0][0], item[1][0]))

            if can_decide:
                candidate: str
                for candidate in allotment_set:
                    can_estimate: bool = True
                    opponent: str
                    for opponent in allotment_set:
                        if opponent == candidate:
                            continue
                        opponent_found: bool = False
                        entry: Tuple[str, str]
                        for entry in subwin_pairs:
                            if (opponent in entry) and (candidate in entry):
                                opponent_found = True
                        if not opponent_found:
                            can_estimate = False

                    if can_estimate:
                        is_winner: bool = True
                        entry: Tuple[str, str]
                        for entry in subwin_pairs:
                            if entry[1] == candidate:
                                is_winner = False
                        if is_winner:
                            logging.info(
                                f"SHORT: {candidate} is best allotment strategy for {fixed_spot}.")

        fixed_allotment: str
        for fixed_allotment in spot_set:
            subwin_pairs: List[Tuple[str, str]] = list()
            can_decide: bool = True

            item: Tuple[Tuple[str, str], Tuple[str, str]]
            for item in uncertain_pairs:
                if fixed_allotment == item[1][0] and item[0][0] == fixed_allotment:
                    can_decide = False

            item: Tuple[Tuple[str, str], Tuple[str, str]]
            for item in win_pairs:
                if fixed_allotment == item[1][0] and item[0][0] == fixed_allotment:
                    subwin_pairs.append((item[0][1], item[1][1]))

            if can_decide:
                candidate: str
                for candidate in spot_set:
                    can_estimate: bool = True
                    opponent: str
                    for opponent in spot_set:
                        if opponent == candidate:
                            continue
                        opponent_found: bool = False
                        entry: Tuple[str, str]
                        for entry in subwin_pairs:
                            if (opponent in entry) and (candidate in entry):
                                opponent_found = True
                        if not opponent_found:
                            can_estimate = False

                    if can_estimate:
                        is_winner: bool = True
                        entry: Tuple[str, str]
                        for entry in subwin_pairs:
                            if entry[1] == candidate:
                                is_winner = False
                        if is_winner:
                            logging.info(
                                f"SHORT: {candidate} is best spot strategy for {fixed_allotment}")


def main(args: argparse.Namespace) -> None:
    """ Entry point. Verifies if short_output_file.txt and long_output_file.txt are present
    in the logging directory. If yes, calls corresponding functions for analysis.

    Args:
        args: Namespace with CLI arguments.
    """
    logdir_path: str = args.logdir
    if args.set_path is not None:
        directory_iterator: List[str] = [args.set_path]
    else:
        directory_iterator: List[str] = os.listdir(logdir_path)
    directory: str
    for directory in directory_iterator:
        full_path: str = directory
        if args.set_path is None:
            full_path = os.path.join(logdir_path, directory)
        if os.path.isdir(full_path):
            logging.info(f"Evaluating dataset: {directory}.")
            logging.info(f"Full path: {full_path}.")
            path_to_long: str = os.path.join(full_path, long_file_name)
            path_to_short: str = os.path.join(full_path, short_file_name)
            have_short: bool = True
            have_long: bool = True
            if not os.path.exists(path_to_short) or not os.path.isfile(path_to_short):
                logging.error(f"{path_to_short} does not exist.")
                have_short = False
            if not os.path.exists(path_to_long) or not os.path.isfile(path_to_long):
                logging.error(f"{path_to_long} does not exist.")
                have_long = False
            if not have_short or not have_long:
                continue
            analyze_short(path_to_short)
            analyze_long(path_to_long)


def parse_arguments() -> argparse.Namespace:
    """ Defines and parses CLI arguments.

    Returns:
        Namespace with parsed CLI arguments.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description='Logdir analyzer.')
    parser.add_argument('--logdir', metavar='DIR', type=str,
            default='./logdir/', help='path to folder with launches')
    parser.add_argument('--set-path', metavar='DIR', type=str, default=None,
            help='name of folder with particular launch')
    args: argparse.Namespace = parser.parse_args()
    return args


if __name__ == "__main__":
    args: argparse.Namespace = parse_arguments()
    path_to_log: str = os.path.join(args.set_path, "analyze_logdir.log")
    setup_logging(path_to_log)
    main(args)

