""" Commonly used methods and structures. """

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

from typing import List

import logging
import os


def setup_logging(path_to_log: str) -> None:
    """ Setups logging.

    Arguments:
        path_to_log: The path to output log file.
    """

    output_directory: str = os.path.dirname(path_to_log)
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
