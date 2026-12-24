#!/bin/sh
# Everything that must pass before a change is merged. CI runs this file too.
set -eu
cd "$(dirname "$0")/.."

blood check
# Only the framework: warnings in the examples and the docs server make a full lint exit with 1.
blood lint core server
blood test
python3 docs/build.py
blood build docs.main -o bin/docs
