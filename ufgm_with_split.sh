#!/usr/bin/env bash
# Launches LR-UFGM in split setting, then aggregates and checks.

# Author: Aliaksandr Nekrashevich
# Email: aliaksandr.nekrashevich@quensu.ca
# (c) Smith School of Business, 2023
# (c) Smith School of Business, 2025

set -uexo pipefail

script_path=`readlink -f "${BASH_SOURCE[0]}"`
script_dir=`dirname "$script_path"`

code_root=`readlink -f "$script_dir"/..`
system_root="${code_root}/system"
launch_root="${code_root}/launch"
experiment_root="${code_root}/experiment"
datasets_root="${experiment_root}/datasets"
presets_root="${code_root}/presets"
job_max="${job_max=32}"

"$launch_root"/provide_configs.py --datadir "${datasets_root}" \
    --config-base "${system_root}/src/conf/example-config.json"

calibrate="${calibrate=0}"
if [[ "$calibrate" -eq 1 ]]; then
    "$launch_root"/provide_configs.py --datadir "${datasets_root}" \
        --config-base "${system_root}/src/conf/example-config.json" --calibrate
fi

nj=8
build_folder="$experiment_root/build_release"
mkdir -p "$build_folder"
cd "$build_folder"
cmake "${system_root}"
make -j "$nj"
cd "${experiment_root}"

src_config_name="algo_config.json"


function process_set {
    set_name="$1"
    logdir_root="$experiment_root/logdir"
    finished_root="$experiment_root/finished_logdirs"
    nj=$(( nj < job_max ? nj : job_max ))
    n_parallel=$(( n_parallel > nj ? nj : n_parallel ))
    if [ ! -d "$finished_root/$set_name" ]; then
        rm -rf "${logdir_root:?}/${set_name}"
        mkdir -p "$logdir_root/$set_name"
        "$script_dir"/split_and_launch.py --src-config-name "$src_config_name" \
            --executable "$build_folder/sea" --job-count "$nj" --parallel-count "$n_parallel" \
            "$datasets_root/$set_name" "$logdir_root/$set_name"

        cat "$logdir_root/$set_name"/split/*/out_test.log > "$logdir_root/$set_name/out_test.log"
        cp "$logdir_root/$set_name/split/0/input.txt" "$logdir_root/$set_name/input.txt"

        "$script_dir"/merge_launches.py "$logdir_root/$set_name"
        "$script_dir"/test_duals.py --input-data "$logdir_root/$set_name/input.txt" \
            --log "$logdir_root/$set_name/out_test.log"
        "$script_dir"/analyze_logdir.py --set-path "$logdir_root/$set_name"

        mkdir -p "${finished_root}"
        rm -rf "${finished_root:?}/$set_name"
        mv "$logdir_root/$set_name" "$finished_root"/$set_name
    fi
}

source "$presets_root"/data_lists.sh
declare maersk_small_sets
declare maersk_medium_sets
declare simple_small_sets
declare simple_medium_sets
declare artificial_small_sets
declare artificial_medium_sets
declare shock_simple_sets
declare shock_artificial_sets

# Simple Group
nj=8
n_parallel=8
for dset in "${simple_small_sets[@]}"; do
    process_set "$dset"
done

nj=8
n_parallel=8
for dset in "${simple_medium_sets[@]}"; do
    process_set "$dset"
done

nj=8
n_parallel=8
for dset in "${shock_simple_sets[@]}"; do
    process_set "$dset"
done

# Artificial Group
nj=8
n_parallel=8
for dset in "${artificial_small_sets[@]}"; do
    process_set "$dset" 
done

nj=8
n_parallel=8
for dset in "${shock_artificial_sets[@]}"; do
    process_set "$dset" 
done

# Maersk Group
nj=8
n_parallel=8
for dset in "${maersk_small_sets[@]}"; do
    process_set "$dset" 
done

nj=8
n_parallel=8
for dset in "${maersk_medium_sets[@]}"; do
    process_set "$dset" 
done

# Large RAM Group
nj=1
n_parallel=1
if [[ "${large_ram}" -eq 1 ]]; then
    for dset in "${artificial_medium_sets[@]}"; do
        process_set "$dset" 
    done
fi

set +uexo
