#!/usr/bin/env bash
# Script to launch validation.

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@queensu.ca
# (c) Smith School of Business, 2023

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

nj=12

build_release="$experiment_root/build_release"
build_folder="${build_release}"
mkdir -p "$build_folder"
cd "$build_folder"
cmake "${system_root}"
make -j "$nj"
cd "${experiment_root}"


function validate_set {
    set_name=$1
    mkdir -p "$experiment_root/valdir/$set_name/"{benders,dumpfolder,ipopt,lr,dcp,gm,eval_story}
    rm -rf "$experiment_root/valdir/$set_name/"*.log
    rm -rf "$experiment_root/valdir/$set_name"/{benders,dumpfolder,ipopt,lr}/*.log
    cp -L "$experiment_root/datasets/$set_name/algo_config.json"  \
        "$experiment_root/valdir/$set_name/config.json"
    "$script_dir"/enable_validation.py --src-json "$experiment_root/valdir/$set_name/config.json" \
        --dst-json "$experiment_root/valdir/$set_name/algo_config.json"
    ln -sf "$experiment_root/datasets/$set_name/input.txt" \
        "$experiment_root/valdir/$set_name/input.txt"
    ln -sf "$system_root/src/logging/log4cpp.properties.opt" \
        "$experiment_root/valdir/$set_name/log4cpp.properties.opt"
    ln -sf "$system_root/src/logging/log4cpp.properties.debug"  \
        "$experiment_root/$set_name/log4cpp.properties.debug"
    time "$build_release/sea" "$experiment_root/valdir/$set_name/algo_config.json"
    mkdir -p "$experiment_root/finished_valdirs"
    rm -rf "$experiment_root/finished_valdirs/$set_name"
    mv "$experiment_root/valdir/$set_name" "$experiment_root/finished_valdirs/$set_name"
}

source "$presets_root"/data_lists.sh
declare simple_small_sets

for dset in "${simple_small_sets[@]}"; do
    validate_set "$dset"
done

set +uexo
