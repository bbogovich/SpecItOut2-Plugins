Every launcher is a POSIX shell script that sources `bin/_py.sh`. Because `sio config` goes to
`scripts/stages.py`, the client's own `config` group (R-PLUG-014.C4) is reached through `python -m
specitout.sio config` only.
