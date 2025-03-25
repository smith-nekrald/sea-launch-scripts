#!/usr/bin/env bash
# Script to perform draft launches on simple small and medium datasets.

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2025

set -uexo pipefail

script_path=`readlink -f "${BASH_SOURCE[0]}"`
script_dir=`dirname "$script_path"`

code_root=`readlink -f "$script_dir"/..`
system_root="${code_root}/system"
experiment_root="${code_root}/experiment"
datasets_root="${experiment_root}/datasets"
presets_root="${code_root}/presets"

"$script_dir"/provide_configs.py --datadir "${datasets_root}" \
  --config-base "${system_root}/src/conf/example-config.json"

nj=8

build_release="$experiment_root/build_release"
build_folder="${build_release}"
mkdir -p "$build_folder"
cd "$build_folder"
cmake "${system_root}"
make -j "$nj"
cd "${experiment_root}"


function process_set_directly {
    set_name="$1"
    logdir_root="$experiment_root/logdir"
    finished_root="$experiment_root/finished_logdirs"
    
    if [ ! -d "$finished_root/$set_name" ]; then
        rm -rf "${logdir_root:?}/$set_name"
        mkdir -p "$logdir_root/$set_name"
        cp -L "$datasets_root/$set_name/algo_config.json" \
            "$logdir_root/$set_name/algo_config.json"
        ln -sf "$experiment_root/datasets/$set_name/input.txt" \
            "$logdir_root/$set_name/input.txt"
        ln -sf "$system_root/src/logging/log4cpp.properties.opt" \
            "$logdir_root/$set_name/log4cpp.properties.opt"
        ln -sf "$system_root/src/logging/log4cpp.properties.debug" \
            "$logdir_root/$set_name/log4cpp.properties.debug"
        mkdir -p "$logdir_root/$set_name"/{dumpfolder,gm,eval_story}

        "$script_dir"/limit_market.py --src-json "$logdir_root/$set_name/algo_config.json" \
            --dst-json "$logdir_root/$set_name/algo_config.json" --limit-market 3

        "$build_release"/sea "$logdir_root/$set_name/algo_config.json"

        "$script_dir"/test_duals.py --input-data "$logdir_root/$set_name/input.txt" \
          --log "$logdir_root/$set_name/out_test.log"
        "$script_dir"/analyze_logdir.py  --set-path "$logdir_root/$set_name"

        mkdir -p "${finished_root}"
        rm -rf "${finished_root:?}/$set_name"
        mv "$logdir_root/$set_name" "$finished_root"/$set_name
    fi
}

source "$presets_root"/data_lists.sh

declare simple_small_sets
for dset in "${simple_small_sets[@]}"; do
    process_set_directly "$dset"
done

declare simple_medium_sets
for dset in "${simple_medium_sets[@]}"; do
    process_set_directly "$dset"
done

declare shock_simple_sets
for dset in "${shock_simple_sets[@]}"; do
    process_set_directly "$dset" 
done

declare artificial_small_sets
for dset in "${artificial_small_sets[@]}"; do
    process_set_directly "$dset" 
done


set +uexo
