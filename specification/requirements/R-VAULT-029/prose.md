One resolver (`runtime/specitout/config.py`) is shared by `sio-vault` and the issue and specification client
`sio`, so the app, the CLI and the skills all read the same file. Only the vault's keys are specified here.
