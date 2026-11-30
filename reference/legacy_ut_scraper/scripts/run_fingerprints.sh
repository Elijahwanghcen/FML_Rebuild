#!/bin/bash
# Fingerprint all unique sources sequentially with polite delay.
export NODE_PATH=$(npm root -g)
cd "$(dirname "$0")"
while IFS=$'\t' read -r src url; do
  if [ -f "../fingerprints/$src.json" ]; then echo "$src cached"; continue; fi
  node fingerprint.js "$url" "$src"
  sleep 3
done < unique_sources.tsv
echo DONE
