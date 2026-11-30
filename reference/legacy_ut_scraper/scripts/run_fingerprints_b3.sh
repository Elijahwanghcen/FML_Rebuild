#!/bin/bash
export NODE_PATH=$(npm root -g)
cd "$(dirname "$0")"
while IFS=$'\t' read -r src url; do
  if [ -f "../fingerprints/$src.json" ]; then echo "$src cached"; continue; fi
  node fingerprint.js "$url" "$src"
  sleep 3
done < unique_sources_b3.tsv
echo B3_FINGERPRINTS_DONE
