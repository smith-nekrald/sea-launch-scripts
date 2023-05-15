#!/usr/bin/env python3

from typing import List
from typing import Optional

import os
import argparse
import logging

short_file_name = "short_output_file.txt"
analyze_log_file_name = "analyze_logdir.output"
duals_log_file_name = "test_duals.output"

DCP_LNG_NAME = "det_cut_plane_allotment"
BND_LNG_NAME = "benders_allotment"
IPOPT_LNG_NAME = "ipopt_allotment"

IPOPT_SPOT_NAME = "ipopt_spot"
LR_SPOT_NAME = "lr_spot"
HBR_SPOT_NAME = "hybrid_spot"


def analyze_no_error(path_to_log):
    logging.info(f"path_to_log: {path_to_log}")
    with open(path_to_log, "r") as file_log:
        for line in file_log:
            if "ERROR" in line:
                logging.info("ERROR in logs!")


def extract_spot_allotment(algo_name):
    informative = algo_name.split(":")[1]
    informative = informative.replace("<", "")
    informative = informative.replace(">", "")
    parts = informative.split(",")
    allotment = parts[0]
    spot = parts[1]
    return allotment, spot


def who_must_win(lhs, rhs):
    if ('hybrid' in lhs) or ('hybrid' in rhs):
        return None
    lhs_lng, lhs_spot = extract_spot_allotment(lhs)
    rhs_lng, rhs_spot = extract_spot_allotment(rhs)
    spot_pair = [lhs_spot, rhs_spot]
    spot_pair.sort()
    lng_pair = [lhs_lng, rhs_lng]
    lng_pair.sort()
    if lhs_lng == rhs_lng:
        check_array = [LR_SPOT_NAME, IPOPT_SPOT_NAME]
        check_array.sort()
        if spot_pair == check_array:
            if lhs_spot == LR_SPOT_NAME:
                return lhs
            elif rhs_spot == LR_SPOT_NAME:
                return rhs
            else:
                logging.warning("Strange!!")
    if lhs_spot == rhs_spot:
        check_array = [IPOPT_LNG_NAME, DCP_LNG_NAME]
        check_array.sort()
        if lng_pair == check_array:
            if lhs_lng == DCP_LNG_NAME:
                return lhs
            elif rhs_lng == DCP_LNG_NAME:
                return rhs
            else:
                logging.warning("Strange!!")
    return None


def good_to_win(lhs, rhs):
    if who_must_win(lhs, rhs) is not None:
        logging.error(f"There should be no assumed winner for the pair: ({lhs}, {rhs})")
    lhs_lng, lhs_spot = extract_spot_allotment(lhs)
    rhs_lng, rhs_spot = extract_spot_allotment(rhs)
    spot_pair = [lhs_spot, rhs_spot]
    spot_pair.sort()
    lng_pair = [lhs_spot, rhs_spot]
    lng_pair.sort()
    if lhs_lng == rhs_lng:
        check_array = [LR_SPOT_NAME, HBR_SPOT_NAME]
        check_array.sort()
        if spot_pair == check_array:
            if lhs_spot == LR_SPOT_NAME:
                return lhs
            elif rhs_spot == LR_SPOT_NAME:
                return rhs
            else:
                logging.warning("Strange!!")
    if lhs_spot == rhs_spot:
        check_array = [BND_LNG_NAME, DCP_LNG_NAME]
        check_array.sort()
        if lng_pair == check_array:
            if lhs_lng == BND_LNG_NAME:
                return lhs
            elif rhs_lng == BND_LNG_NAME:
                return rhs
            else:
                logging.warning("Strange!!")
    return None


def setup_logging(path_to_log: str) -> None:
    """ Setups logging.

    Arguments:
        path_to_log: The path to output log file.
    """

    output_directory = os.path.dirname(path_to_log)
    if not os.path.exists(output_directory):
        os.makedirs(output_directory)

    handler: logging.Handler
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    logger: logging.Logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    file_handler: logging.FileHandler = logging.FileHandler(path_to_log)
    file_handler.setLevel(logging.DEBUG)

    console_handler: logging.StreamHandler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    formatter: logging.Formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s')
    handlers: List[logging.Handler] = [file_handler, console_handler]

    handler_item: logging.Handler
    for handler_item in handlers:
        handler_item.setFormatter(formatter)
        logger.addHandler(handler_item)


def process_info(lhs, rhs, always_positive, always_negative, confidence_winner,
        confidence_certain, sure_std_winner, abs_rel_parity):
    logging.info(f"process_info: {lhs}, {rhs}")
    if confidence_certain is None:
        is_parity = False
    else:
        is_parity = (confidence_certain < 60)
    is_parity = (is_parity or abs_rel_parity)
    if who_must_win(lhs, rhs) is not None:
        logging.info("[must case]")
        assumed_winner = who_must_win(lhs, rhs)
        assumed_looser = None
        for item in [lhs, rhs]:
            if item != assumed_winner:
                assumed_looser = item
        for item in [lhs, rhs]:
            if item not in [assumed_looser, assumed_winner]:
                logging.error("{item} is assumed to be in [ {assumed_looser}, {assumed_winner} ]")
        if sure_std_winner is not None and not is_parity:
            if assumed_winner != sure_std_winner:
                logging.error("STD: assumed: " + assumed_winner + " got: " + sure_std_winner)
            else:
                logging.info(assumed_winner,  " > " , assumed_looser, " sure level: 1 (best)")
        elif ((always_positive or always_negative)
                and (confidence_winner is not None) and not is_parity):
            if assumed_winner != confidence_winner:
                assert assumed_winner == confidence_winner
                logging.error(f"Assumed winner {assumed_winner} != confidence_winner {confidence_winner}.")
            else:
                logging.info(f"{assumed_winner}   >  {assumed_looser},  sure level: 2 (medium), "
                             f"confidence :  {confidence_certain}")
        elif (confidence_winner is not None) and not is_parity:
            if assumed_winner != confidence_winner:
                logging.error(f"Assumed winner != confidence winner, assumed_winner = {assumed_winner},"
                    f"confidence_winner = {confidence_winner}, confidence= {confidence_certain}")
            else:
                logging.info(f"{assumed_winner}   >   {assumed_looser},  sure level: 3 (low), "
                             f"confidence : {confidence_certain}")
        elif is_parity or (always_positive and always_negative):
            logging.info(f"Parity: {assumed_winner} = {assumed_looser}")
        else:
            logging.info("Assumed winner: {assumed_winner}.")
            logging.info("Assumed looser: {assumed_looser}.")
            logging.info("Problem scale: {confidence_certain}.")
            logging.info("Must win is not win!")
    elif good_to_win(lhs, rhs) is not None:
        assumed_winner = good_to_win(lhs, rhs)
        assumed_looser = None
        for item in [lhs, rhs]:
            if item != assumed_winner:
                assumed_looser = item
        for item in [lhs, rhs]:
            assert item in [assumed_looser, assumed_winner]
        winner, looser = assumed_winner, assumed_looser
        if sure_std_winner is not None and not is_parity:
            if assumed_winner != sure_std_winner:
                winner, looser = assumed_looser, assumed_winner
                logging.info("sure_std_winner is not assumed!")
            logging.info(f"{winner} > {looser} sure level: 1 (best)")
        elif (always_positive or always_negative) and (confidence_winner is not None) and not is_parity:
            if assumed_winner != confidence_winner:
                winner, looser = assumed_looser, assumed_winner
                logging.info("confidence_winner is not assumed!")
            logging.info(f"{winner} > {looser}, sure level: 2 (medium), confidence : {confidence_certain}")
        elif confidence_winner is not None and not is_parity:
            logging.info(f"{assumed_winner} is assumed_winner")
            logging.info(f"{confidence_winner} is confidence_winner")
            if assumed_winner != confidence_winner:
                winner, looser = assumed_looser, assumed_winner
                logging.info("confidence_winner is not assumed!")
            logging.info(f"{winner} > {looser}, sure level: 3 (low), confidence: {confidence_certain}")
        elif is_parity or (always_positive and always_negative):
            logging.info(f"Parity: {assumed_winner} = {assumed_looser}")
        else:
            logging.info("GOOD to WIN not work (winner, looser): ({assumed_winner}, {assumed_looser})")


def analyze_short(path_to_short):
    always_positive: Optional[bool] = None
    always_negative: Optional[bool] = None
    confidence_winner: Optional[str] = None
    confidence_certain: Optional[float] = None
    sure_winner = None
    abs_rel_parity = None

    with open(path_to_short, "r") as file_short:
        for line in file_short:
            tokens = line.strip().split()
            if len(tokens) == 0:
                continue
            if tokens[0].startswith("MAX_ABSOLUTE_RELATIVE"):
                abs_rel_parity =  (tokens[3] == "true")
                print("MAX_ABS_REL: ", tokens[1], " abs_parity: ", abs_rel_parity)
            if (tokens[0].startswith("StrategicAlgorithm") and \
                    tokens[2].startswith("StrategicAlgorithm") and \
                    tokens[1] == "vs"):
                lhs = tokens[0]
                rhs = tokens[2]
                always_positive = None
                always_negative = None
                confidence_winner = None
                confidence_certain = None
                sure_winner = None
                abs_rel_parity = None

            if tokens[0] == "alwaysNegative":
                always_negative = (tokens[-1] == "true")

            if tokens[0] == "alwaysPositive":
                always_positive = (tokens[-1] == "true")

            if tokens[0].startswith("CONFIDENCE"):
                confidence_winner = tokens[1]
                confidence_certain = float(tokens[-1])

            if tokens[0].startswith("StrategicAlgorithm") and tokens[1] != "vs":
                assert lhs == tokens[0]
                assert rhs == tokens[-1]

                if "(is_worse_than)" in tokens:
                    sure_winner = rhs
                if "(is_better_than)" in tokens:
                    sure_winner = lhs

                # This is the last information about algorithms,
                # so we need to process it here.

                bad_keys = ["zero", "nospot", "null"]
                stop_now = False
                for some_key in bad_keys:
                    if some_key in lhs or some_key in rhs:
                        stop_now = True
                        break
                if stop_now:
                    continue
                process_info(lhs, rhs, always_positive, always_negative, confidence_winner,
                             confidence_certain, sure_winner, abs_rel_parity)


def main(args):
    logdir_path = args.logdir
    directory_iterator = os.listdir(logdir_path)
    if args.set_path is not None:
        directory_iterator = [args.set_path]
    for directory in directory_iterator:
        full_path = directory
        if args.set_path is None:
            full_path = os.path.join(logdir_path, directory)
        if os.path.isdir(full_path):
            logging.info(f"WinOrLoose -- Evaluating dataset: {directory}.")
            logging.info(f"WinOrLoose -- Full path: {full_path}.")

            path_to_short = os.path.join(full_path, short_file_name)

            path_to_log_1 = os.path.join(full_path, analyze_log_file_name)
            path_to_log_2 = os.path.join(full_path, duals_log_file_name)

            if not os.path.exists(path_to_short) or not os.path.isfile(path_to_short):
                logging.error("No short reference file!")
                exit(0)

            analyze_short(path_to_short)
            analyze_no_error(path_to_log_1)
            analyze_no_error(path_to_log_2)


def parse_arguments():
    parser = argparse.ArgumentParser(description= 'Final checker.')
    parser.add_argument('--logdir', metavar='DIR', type=str, default='./logdir/',
            help='path to folder with launches')
    parser.add_argument('--set-path', metavar='DIR', type=str, default=None,
            help='name of folder with particular launch')
    parser.add_argument('--conclusion', metavar='FILE', type=str, default='./win_or_loose.output',
            help="Path to the output file.")
    args = parser.parse_args()
    return args


if __name__ == "__main__":
    args = parse_arguments()
    setup_logging(args.conclusion)
    main(args)
