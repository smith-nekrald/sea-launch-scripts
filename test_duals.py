#!/usr/bin/env python3
""" Executable script to check if dual variables are relevant. """

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from typing import TextIO
from typing import Optional
from typing import Type
from typing import List
from typing import Dict

import sys
import os
import argparse
import logging
import pathlib

from common import setup_logging

_file_path: pathlib.Path = pathlib.Path(__file__)
_code_path: str =  str(_file_path.absolute().parent.parent)
_data_path: str = os.path.join(_code_path, 'data')
sys.path.append(_data_path)

from generation.input_data import InputData
from generation.input_io import read_input_data

EventType: Type[InputData.EventType] = InputData.EventType
ArcType: Type[InputData.ArcType] = InputData.ArcType

CAPACITY_THRESHOLD: int = 10
BIG_LAMBDA_THRESHOLD: float = 1.0
SMALL_LAMBDA_THRESHOLD: float = 1e-5


class Duals:
    """ Represents dual variable point.

    Attributes:
         mu_values: The values of mu dual variables.
         lambda_values: The values of lambda dual variables.
    """
    def __init__(self) -> None:
        """ Initialization method. """
        self.mu_values: Optional[List[float]] = None
        self.lambda_values: Optional[List[float]] = None


class UpdateDualsEvent:
    """ Structure to store duals, alongside with the time when these duals were updated.

    Attributes:
        duals: The structure with dual variables.
        real_time: The real time of update.
        relative_time: The relative time of update.
    """
    def __init__(self) -> None:
        """ Initialization method."""
        self.duals: Optional[Duals] = None
        self.real_time: Optional[float] = None
        self.relative_time: Optional[int] = None


class LRIndex:
    """ Helps to convert travel arc indices to a consecutive indexation range.

    Attributes:
        arc2index: Converts source arc index to consecutive index, for travel arcs.
        index2arc: Maps consecutive index to the corresponding arc.
    """
    def __init__(self, input_data: InputData) -> None:
        self.arc2index: Dict[int, int] = dict()
        self.index2arc: Dict[int, InputData.Arc] = dict()
        index: int = 0
        arc: InputData.Arc
        for arc in input_data.array_arcs:
            if arc.type_ == ArcType.travel:
                self.arc2index[arc.id_] = index
                self.index2arc[index] = arc
                index += 1


def parse_arguments() -> argparse.Namespace:
    """ Defines and parses CLI arguments.

    Returns:
        Namespace with parsed CLI arguments.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description='Checking dual variables to track capacity utilization.')
    parser.add_argument(
        '--input-data', metavar='IDT', required=True, type=str, help='path to input data')
    parser.add_argument('--log', metavar='LOG', required=True, type=str, help='path to log file')
    args: argparse.Namespace = parser.parse_args()
    return args


def perform_check(update_history: List[UpdateDualsEvent],
                  arc_counts: List[int], input_data: InputData) -> None:
    """ Checks Duals for anomalies.

    Args:
        update_history: History with dual variables (each entry is obtained at some update).
        arc_counts: Capacity on arcs.
        input_data:  Input Data with statistics about market.
    """
    lr_index: LRIndex = LRIndex(input_data)
    update_index: int = 0

    arc2lambda: List[Optional[float]] = [None for _ in input_data.array_arcs]
    arc2index: Dict[int, int] = lr_index.arc2index
    arc2count: List[int] = arc_counts

    vessel: Optional[InputData.VesselData] = None
    event: InputData.Event
    for event in input_data.array_events:
        while (update_index + 1 < len(update_history) and
               update_history[update_index + 1].real_time < event.real_time):
            if update_history[update_index + 1].relative_time > event.relative_time:
                logging.error("Update history is created wrongly.")
                logging.error("Relative time inequality contradicts to the real time inequality!")
                raise RuntimeError("Update history is created wrongly.")
            update_index += 1
        duals: Duals = update_history[update_index].duals
        if event.type_ == EventType.cutoff:
            idx_itinerary: int
            for idx_itinerary in event.related_itinerary_ids:
                itinerary: InputData.Itinerary = input_data.array_itineraries[idx_itinerary]
                arc: InputData.Arc
                for arc in itinerary.ordered_arcs:
                    if arc.type_ == ArcType.travel:
                        vessel_id: int = arc.vessel_id
                        vessel = input_data.array_vessels[vessel_id]
                        capacity: int = vessel.capacity
                        lambda_id: int = arc2index[arc.id_]
                        arc2lambda[arc.id_] = duals.lambda_values[lambda_id]
                        EPS: float = 1e-5
                        if arc_counts[arc.id_] >= capacity and arc2lambda[arc.id_] < EPS:
                            logging.warning("Violation (in the progress) for arc_id = ",
                                   arc.id_, " -- capacity overflow with small lambda ")

    arc: InputData.Arc
    for arc in input_data.array_arcs:
        if arc.type_ == ArcType.travel:
            capacity: int = vessel.capacity

            if (arc2count[arc.id_] > capacity + CAPACITY_THRESHOLD
                    and arc2lambda[arc.id_] < SMALL_LAMBDA_THRESHOLD):
                logging.error("Capacity overflow with small lambda.")
                logging.error(f"Error overfill for arc with id {arc.id_}.")
                lambda_: float = arc2lambda[arc.id_]
                count_: int = arc2count[arc.id_]
                logging.error(f"lambda = {lambda_} count = {count_} capacity = {capacity}")
                raise RuntimeError("Capacity overflow with small lambda!")

            if (arc2count[arc.id_] + CAPACITY_THRESHOLD < capacity
                    and arc2lambda[arc.id_] > BIG_LAMBDA_THRESHOLD):
                logging.error(f"Capacity underfill with big lambda.")
                logging.error(f"Error underfill for arc with id = {arc.id_}.")
                lambda_: float = arc2lambda[arc.id_]
                count_: int = arc2count[arc.id_]
                logging.error(f"lambda = {lambda_} count = {count_} capacity = {capacity}")
                raise RuntimeError("Capacity underfill with big lambda!")


def process_log(log_file: TextIO, input_data: InputData) -> None:
    """ Reads log file and calls checking API.

    Args:
        log_file: The file with duals log.
        input_data: InputData with statistics about market.
    """
    algo_id: Optional[str] = None
    update_history: Optional[List[UpdateDualsEvent]] = None
    while True:
        line: str = log_file.readline()
        if not line:
            break
        if "Evaluation Started:" in line:
            tokens: List[str] = line.strip().split()
            algo_id: str = tokens[-3]
            update_history: List[UpdateDualsEvent] = list()
            continue
        if "Updated_Duals" in line:
            tokens: List[str] = line.strip().split()
            relative_time: int = int(tokens[-1])
            real_time: float = float(tokens[-4])
            update: UpdateDualsEvent = UpdateDualsEvent()
            update.real_time = real_time
            update.relative_time = relative_time
            log_file.readline()
            lambda_line: str = log_file.readline()
            lambda_values: List[float] = [
                float(value) for value in  lambda_line.strip().split()[1:]]
            mu_line: str = log_file.readline()
            mu_values: List[float] = [float(value) for value in mu_line.strip().split()[1:]]
            duals: Duals = Duals()
            duals.mu_values = mu_values
            duals.lambda_values = lambda_values
            update.duals = duals
            update_history.append(update)
            log_file.readline()
        if "Final counts on all arcs:" in line:
            line: str = log_file.readline()
            tokens: List[str] = line.strip().split()
            counts: List[int] = [int(value) for value in tokens[3:]]
            if "hybrid" not in algo_id and "lr" in algo_id and "nospot" not in algo_id:
                perform_check(update_history, counts, input_data)


def main(args: argparse.Namespace) -> None:
    """ Executable entry point. Opens log file with duals and calls relevant functions.

    Args:
        args: Namespace with parsed CLI arguments.
    """
    input_data: InputData = read_input_data(args.input_data)
    log_file: TextIO
    with open(args.log, "r") as log_file:
        process_log(log_file, input_data)


if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    args: argparse.Namespace = parse_arguments()
    path_for_logging: str = os.path.join(os.path.dirname(args.log), 'test_duals.log')
    setup_logging(path_for_logging)
    main(args)
