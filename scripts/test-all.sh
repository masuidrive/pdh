#!/bin/sh
# 製品の通常試験。pdh の試験は tools/test-all.sh にある。
cd "$(dirname "$0")/.." && exec bash tools/test-all.sh
