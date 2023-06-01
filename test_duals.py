#!/usr/bin/env python3

import os
import sys
import argparse

sys.path.append('../data')
sys.path.append('data')

from generation.input_data import InputData
from generation.input_io import read_input_data

EventType = InputData.EventType
ArcType = InputData.ArcType

CAPACITY_THRESHOLD = 10
BIG_LAMBDA_THRESHOLD = 1.0
SMALL_LAMBDA_THRESHOLD = 1e-5


class Duals:
    def __init__(self):
        self.mu_values = None
        self.lambda_values = None


class UpdateDualsEvent:
    def __init__(self):
        self.duals = None
        self.real_time = None
        self.relative_time = None


class LRIndex:
    def __init__(self, input_data):
        self.arc2index = {}
        self.index2arc = {}
        index = 0
        for arc in input_data.array_arcs:
            if arc.type_ == ArcType.travel:
                self.arc2index[arc.id_] = index
                self.index2arc[index] = arc
                index += 1


def parse_arguments():
    parser = argparse.ArgumentParser(
        description=
            'Checking dual variables to track capacity utilization.')
    parser.add_argument(
            '--input-data', metavar='ID',
            required=True,
            type=str,
            help='path to input data')
    parser.add_argument(
            '--log', metavar='LG',
            required=True,
            type=str,
            help='path to log file')
    args = parser.parse_args()
    return args


def perform_check(update_history, arc_counts, input_data):
    lr_index = LRIndex(input_data)

    update_index = 0

    arc2lambda = [ None for _ in input_data.array_arcs ]
    arc2index = lr_index.arc2index
    arc2count = arc_counts

    for event in input_data.array_events:
        while (update_index + 1 < len(update_history)) and \
            (update_history[update_index + 1].real_time < event.real_time):
            assert update_history[update_index + 1].relative_time <= event.relative_time, \
                    "Update history is created wrongly: relative time inequality contradicts to the real time inequlity!"
            update_index += 1
        duals = update_history[update_index].duals
        if event.type_ == EventType.cutoff:
            for idx_itinerary in event.related_itinerary_ids:
                itinerary = input_data.array_itineraries[idx_itinerary]
                for arc in itinerary.ordered_arcs:
                    if arc.type_ == ArcType.travel:
                        vessel_id = arc.vessel_id
                        vessel = input_data.array_vessels[vessel_id]
                        capacity = vessel.capacity
                        lambda_id = arc2index[arc.id_]
                        arc2lambda[arc.id_] = duals.lambda_values[lambda_id]
                        if arc_counts[arc.id_] >= capacity and arc2lambda[arc.id_] < 1e-5:
                            print ("Violation (in the progress) for arc_id = ", arc.id_, " -- capacity overflow with small lambda ")

    for arc in input_data.array_arcs:
        if arc.type_ == ArcType.travel:
            vessel_id = arc.vessel_id
            capacity = vessel.capacity

            if arc2count[arc.id_] > capacity + CAPACITY_THRESHOLD and arc2lambda[arc.id_] < SMALL_LAMBDA_THRESHOLD:
                raise RuntimeError("Capacity overflow with small lambda: \
                        Error overfill for arc with id = {} lambda = {} count = {} capacity = {}".format(
                            arc.id_, arc2lambda[arc.id_], arc2count[arc.id_], capacity))
            if arc2count[arc.id_] + CAPACITY_THRESHOLD < capacity and arc2lambda[arc.id_] > BIG_LAMBDA_THRESHOLD:
                raise RuntimeError("Capacity underfill with big lambda: \
                        Error underfill for arc with id = {} lambda = {} count = {} capacity = {}".format(
                            arc.id_, arc2lambda[arc.id_], arc2count[arc.id_], capacity))


def process_log(log_file, input_data):
    set_id = None
    algo_id = None
    update_history = None
    while True:
        line = log_file.readline()
        if not line:
            break

        if "Evaluation Started:" in line:
            tokens = line.strip().split()
            set_id = tokens[-1]
            algo_id = tokens[-3]
            update_history = []
            continue

        if "Updated_Duals" in line:
            tokens = line.strip().split()
            relative_time = int(tokens[-1])
            real_time = float(tokens[-4])
            update = UpdateDualsEvent()
            update.real_time = real_time
            update.relative_time = relative_time
            log_file.readline()
            lambda_line = log_file.readline()
            lambda_values = [ float(value) for value in  lambda_line.strip().split()[1:]]
            mu_line = log_file.readline()
            mu_values = [ float(value) for value in mu_line.strip().split()[1:]]
            duals = Duals()
            duals.mu_values = mu_values
            duals.lambda_values = lambda_values
            update.duals = duals
            update_history.append(update)
            log_file.readline()

        if "Final counts on all arcs:" in line:
            line = log_file.readline()
            tokens = line.strip().split()
            counts = [int(value) for value in tokens[3:]]
            if "hybrid" not in algo_id and "lr" in algo_id and "nospot" not in algo_id:
                perform_check(update_history, counts, input_data)


def main(args):
    input_data = read_input_data(args.input_data)
    with open(args.log, "r") as log_file:
        process_log(log_file, input_data)


if __name__ == '__main__':
    args = parse_arguments()
    main(args)
