#!/usr/bin/env bash
# Copies debug datasets from presets folder to the experiment location and samples according
# to preset configuration.

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2025

set -xeuo pipefail

script_path=`readlink -f "${BASH_SOURCE[0]}"`
script_dir=`dirname "$script_path"`

code_root=`readlink -f "$script_dir"/..`
data_root="${code_root}/data"
presets_root="${code_root}/presets"
experiment_root="${code_root}/experiment"
datasets_root="${experiment_root}/datasets"


source "$presets_root"/data_lists.sh
declare debug_dataset_list

if [[ ! -f "$datasets_root" ]]; then
    mkdir -p "$datasets_root"
    cp "$presets_root"/default_config.txt "$datasets_root"
    for item in "${debug_dataset_list[@]}"; do
        cp -r "$presets_root"/"$item" "$datasets_root"
    done
fi


mkdir -p "$experiment_root/logs/"
for dataset in "${debug_dataset_list[@]}"; do
    "$data_root"/create_data.py --testdir "$datasets_root/$dataset" --rootdir "$datasets_root" \
        --logging-dir "$experiment_root/logs/" --memory-tricks
done


set +xeuo pipefail
