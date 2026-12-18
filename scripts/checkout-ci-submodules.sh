#!/usr/bin/env bash
set -euo pipefail

# Retry runner network failures and avoid HTTP/2 stream resets during fetch.
for delay in 10 20; do
    if git -c http.version=HTTP/1.1 submodule update --init --depth 1 -- "$@"; then
        exit 0
    fi
    echo "Submodule checkout failed. Retrying in ${delay}s."
    sleep "$delay"
done

git -c http.version=HTTP/1.1 submodule update --init --depth 1 -- "$@"
