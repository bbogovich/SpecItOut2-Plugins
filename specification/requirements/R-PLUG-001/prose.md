`build.sh` only runs `build.py`. The order is fixed: the builder's own tests, staging of all three plugins,
then per plugin its build step and tests. Each subprocess is limited to 900 seconds.
