#!/bin/sh
# Build all three plugins into release/<plugin>/<version>/ (git-ignored): see build.py.
exec python3 "$(dirname "$0")/build.py" "$@"
