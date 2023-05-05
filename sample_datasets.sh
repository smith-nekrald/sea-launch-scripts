#!/usr/bin/env bash
set -xeuo pipefail

script_path=`readlink -f "${BASH_SOURCE[0]}"`
script_dir=`dirname "$script_path"`

code_root=`readlink -f "$script_dir"/..`
data_root="${code_root}/data"
presets_root="${code_root}/presets"
experiment_root="${code_root}/experiment"
datasets_root="${experiment_root}/datasets"



if [[ ! -f "$datasets_root" ]]; then
    mkdir -p "$datasets_root"
    cp -r "$presets_root"/data* "$datasets_root"
    cp "$presets_root"/default_config.txt "$datasets_root"
fi


source "$presets_root"/data_lists.sh


python3 "$data_root"/create_data.py --size tiny --rootdir  "$datasets_root"
python3 "$data_root"/create_data.py --size small --rootdir "$datasets_root"
python3 "$data_root"/create_data.py --size medium --rootdir "$datasets_root"

for mset in ${maersk_sets[@]}; do
    "$data_root"/create_data.py --testdir "$datasets_root/$mset" \
        --rootdir "$datasets_root" --memory-tricks
done


set +xeuo pipefail
