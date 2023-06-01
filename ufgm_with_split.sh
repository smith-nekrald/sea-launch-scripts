#!/usr/bin/env bash 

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

"$launch_root"/provide_configs.py --datadir "${datasets_root}" --config-base "${system_root}/src/conf/example-config.json" 

if [[ $calibrate -eq 1 ]]; then
    "$launch_root"/provide_configs.py --datadir "${datasets_root}" --config-base "${system_root}/src/conf/example-config.json" --calibrate
fi


nj=12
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
        "$script_dir"/split_and_launch.py --src-config-name "$src_config_name" --executable "$build_folder/sea" --job-count "$nj" --parallel-count "$n_parallel" "$datasets_root/$set_name" "$logdir_root/$set_name"

        cat "$logdir_root/$set_name"/split/*/out_test.log > "$logdir_root/$set_name/out_test.log"
        cp "$logdir_root/$set_name/split/0/input.txt" "$logdir_root/$set_name/input.txt"

        "$script_dir"/merge_launches.py "$logdir_root/$set_name"
        "$script_dir"/test_duals.py --input-data "$logdir_root/$set_name/input.txt" --log "$logdir_root/$set_name/out_test.log" > "$logdir_root/$set_name/test_duals.output"
        "$script_dir"/analyze_logdir.py --set-path "$logdir_root/$set_name"  > "$logdir_root/$set_name/analyze_logdir.output"
        # "$script_dir"/win_or_loose.py --logdir "$logdir_root" --set-path "$logdir_root/$set_name" > "$logdir_root/$set_name/win_or_loose.output"

        mkdir -p "${finished_root}"
        rm -rf "${finished_root:?}/$set_name"
        mv "$logdir_root/$set_name" "$finished_root"/$set_name
    fi
}

source "$presets_root"/data_lists.sh

nj=6
n_parallel=6
for dset in ${maersk_small_sets[@]}; do
    process_set "$dset" 
done


nj=12
n_parallel=12
for dset in ${simple_small_sets[@]}; do
    process_set "$dset"
done

nj=12
n_parallel=6
for dset in ${artificial_small_sets[@]}; do
    process_set "$dset" 
done

nj=6
n_parallel=6
for dset in ${simple_medium_sets[@]}; do
    process_set "$dset"
done

nj=4
n_parallel=4
for dset in ${maersk_medium_sets[@]}; do
    process_set "$dset" 
done

#if [[ $large_ram -eq 1 ]]; then
nj=2
n_parallel=2
for dset in ${artificial_medium_sets[@]}; do
    process_set "$dset" 
done
#fi

