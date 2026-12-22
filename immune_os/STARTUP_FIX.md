# Startup reliability update

The duplicate launch on port 8893 previously printed a misleading startup message before failing with EADDRINUSE. The server now binds before opening audit files. If a compatible local AEGIS verification endpoint responds, the command reports that a gateway is already running and exits successfully without opening another audit. An occupied unrelated/unverified port reports a short error instead of a traceback. The default is 8893.

Newly launched servers on macOS/Linux also take a nonblocking exclusive advisory lock per canonical audit path, preventing two updated processes from writing the same audit on different ports. This lock does not protect against older versions or other processes that ignore advisory locks. Do not run an older and newer server against the same audit path. The currently running older process was left running, and its audit was untouched. When it is stopped normally, a subsequent launch uses the new lock. If the audit path cannot be opened, the service runs fail-closed.

## Actual tests
On the user's Apple Silicon MacBook:
- 3/3 startup tests (duplicate port, foreign port, duplicate audit on different ports).
- 8/8 engine tests and 10/10 checkpoint tests.
- 40/40 Phase 8 regression cases and 10/10 stress/recovery checks.
- 50/50 original HTTP fixture decisions.
- The running port 8893 returned valid=true and checkpoint_valid=true, with the same 12 entries and hash before and after the duplicate launch test.

The earlier measured reports remain unchanged. The new report is startup-regression.json. The previous phase9 source manifest is historical evidence, not the hash of this new startup patch.
