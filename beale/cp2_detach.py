"""Start a command detached from the launching shell (own session, stdout/stderr appended to a log), so a long
resumable M8.17 job (the mirror fetch, the GPU phase workers) keeps running after the session that started it ends.

    .venv/bin/python -I beale/cp2_detach.py LOGFILE CMD [ARG ...]
Prints the detached process id. Stop the jobs with their STOP files (documented in results/corpus_passes2.md).
"""
import os
import sys

if __name__ == "__main__":
    log, cmd = sys.argv[1], sys.argv[2:]
    pid = os.fork()
    if pid:
        os.waitpid(pid, 0)
        sys.exit(0)
    os.setsid()
    pid2 = os.fork()
    if pid2:
        print(pid2, flush=True)
        os._exit(0)
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    nul = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nul, 0)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    os.execvp(cmd[0], cmd)
