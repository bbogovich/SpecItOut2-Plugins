Keeps the queue's rules in one module so the CLI, the HTTP API and the app agree.
The operations that write the queue (`queue_api.py`, part of A-ISSUE-2) apply these rules; this module stays free of I/O.
