#!/usr/bin/env python2

import os
import argparse

long_file_name = "long_output_file.txt"
short_file_name = "short_output_file.txt"

def analyze_long(path_to_long):
    with open(path_to_long, "r") as file_long:
        empty_containers_algo = None
        for line in file_long:
            tokens = line.strip().split()
            if line.startswith("Algorithm: "):
                if empty_containers_algo is not None:
                    print "INFO: algo ", current_algo, " used ", \
                            empty_containers_algo, " empty containers"
                current_algo = line
                empty_containers_algo = 0
            elif line.startswith("Launch: "):
                set_id = int(line.strip().split()[-1])
            elif line.startswith("complete_profit"):
                current_profit = float(line.strip().split()[-1])
                if current_profit < 0:
                    print "ERROR: algo ", current_algo, " set ",  \
                            set_id, " negative value: current_profit"
                if current_profit > revenue_estimation:
                    print "ERROR: profit exceeds revenue_estimation"
                    print "algo: ", current_algo
                    print "set_id: ", set_id
            elif line.startswith("revenue_estimation"):
                tokens = line.strip().split()
                revenue_estimation = float(tokens[2])
            elif line.startswith("full_profit"):
                spot_profit = float(tokens[5])
                allotment_profit = float(tokens[8])
                empty_count = int(tokens[23])
                empty_containers_algo += empty_count
                if spot_profit < 0:
                    print "WARNING: spot profit is negative."
                    print "algo: ", current_algo
                    print "set_id: ", set_id
                if allotment_profit < 0:
                    print "WARNING: allotment profit is negative."
                    print "algo: ", current_algo
                    print "set_id: ", set_id

def extract_spot_allotment(algo_name):
    informative = algo_name.split(":")[1]
    informative = informative.replace("<", "")
    informative = informative.replace(">", "")
    parts = informative.split(",")
    allotment = parts[0]
    spot = parts[1]
    return allotment, spot



def analyze_short(path_to_short):
    with open(path_to_short, "r") as file_short:
        win_pairs = []
        uncertain_pairs = []

        spot_set = set()
        allotment_set = set()

        for line in file_short:
            tokens = line.strip().split()
            if len(tokens) == 0:
                continue
            if (tokens[0].startswith("StrategicAlgorithm") and \
                    tokens[2].startswith("StrategicAlgorithm") and \
                    tokens[1] == "vs"):
                lhs = tokens[0]
                rhs = tokens[2]
                lng, spt = extract_spot_allotment(lhs)
                allotment_set.add(lng)
                spot_set.add(spt)
                lng, spt = extract_spot_allotment(rhs)
                allotment_set.add(lng)
                spot_set.add(spt)

            if (tokens[0].startswith("StrategicAlgorithm") and
                    tokens[1] != "vs"):
                assert lhs == tokens[0]
                assert rhs == tokens[-1]

                lhs = extract_spot_allotment(lhs)
                rhs = extract_spot_allotment(rhs)

                if "(uncertain_testing)" in tokens:
                    uncertain_pairs.append( (lhs, rhs) )
                if "(is_worse_than)" in tokens:
                    win_pairs.append( (rhs, lhs) )
                if "(is_better_than)" in tokens:
                    win_pairs.append( (lhs, rhs) )

        for fixed_spot in spot_set:
            subwin_pairs = []
            can_decide = True

            for item in uncertain_pairs:
                if fixed_spot == item[1][1] and item[0][1] == fixed_spot:
                    can_decide = False

            for item in win_pairs:
                if fixed_spot == item[1][1] and item[0][1] == fixed_spot:
                    subwin_pairs.append((item[0][0], item[1][0]))

            if can_decide:
                for candidate in allotment_set:
                    can_estimate = True
                    for opponent in allotment_set:
                        if opponent == candidate:
                            continue;
                        opponent_found = False
                        for item in subwin_pairs:
                            if (opponent in item) and (candidate in item):
                                opponent_found = True
                        if not opponent_found:
                            can_estimate = False

                    if can_estimate:
                        is_winner = True
                        for item in subwin_pairs:
                            if item[1] == candidate:
                                is_winner = False
                        if is_winner:
                            print "SHORT INFO: {} is best allotment strategy for {}".format(
                                candidate, fixed_spot)

        for fixed_allotment in spot_set:
            subwin_pairs = []
            can_decide = True

            for item in uncertain_pairs:
                if fixed_allotment == item[1][0] and item[0][0] == fixed_allotment:
                    can_decide = False

            for item in win_pairs:
                if fixed_allotment == item[1][0] and item[0][0] == fixed_allotment:
                    subwin_pairs.append((item[0][1], item[1][1]))

            if can_decide:
                for candidate in spot_set:
                    can_estimate = True
                    for opponent in spot_set:
                        if opponent == candidate:
                            continue
                        opponent_found = False
                        for item in subwin_pairs:
                            if (opponent in item) and (candidate in item):
                                opponent_found = True
                        if not opponent_found:
                            can_estimate = False

                    if can_estimate:
                        is_winner = True
                        for item in subwin_pairs:
                            if item[1] == candidate:
                                is_winner = False
                        if is_winner:
                            print "SHORT INFO: {} is best spot strategy for {}".format(
                                candidate, fixed_allotment)


def main(args):
    logdir_path = args.logdir
    if args.set_path is not None:
        directory_iterator = [args.set_path]
    else:
        directory_iterator = os.listdir(logdir_path)
    for directory in directory_iterator:
        full_path = directory
        if args.set_path is None:
            full_path = os.path.join(logdir_path, directory)
        if os.path.isdir(full_path):
            print "Evaluating dataset: ", directory
            print "Full path: ", full_path
            path_to_long = os.path.join(full_path, long_file_name)
            path_to_short = os.path.join(full_path, short_file_name)
            have_short = True
            have_long = True
            if not os.path.exists(path_to_short) \
                    or not os.path.isfile(path_to_short):
                print "ERROR: {} does not exist".format(path_to_short)
                have_short = False
            if not os.path.exists(path_to_long) \
                    or not os.path.isfile(path_to_long):
                print "ERROR: {} does not exist".format(path_to_long)
                have_long = False
            if not have_short or not have_long:
                continue
            analyze_short(path_to_short)
            analyze_long(path_to_long)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description=
            'Logdir analyzer.')
    parser.add_argument(
            '--logdir', metavar='DIR',
            type=str,
            default='./logdir/',
            help='path to folder with launches')
    parser.add_argument(
            '--set-path', metavar='DIR',
            type=str,
            default=None,
            help='name of folder with particular launch')
    args = parser.parse_args()
    return args


if __name__ == "__main__":
    args = parse_arguments()
    main(args)

