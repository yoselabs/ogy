#!/bin/sh
# Runs on every push to main.
python3 req.py check || exit 1
