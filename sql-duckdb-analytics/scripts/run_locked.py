#!/usr/bin/env python3
"""Run one command under an operating-system write lock.

DuckDB's allowed folders are readable AND writable, so the sandbox prelude
alone leaves every input folder writable to the query. This wrapper adds the
read-only part: the command it starts may create, change, rename or delete
files only inside --write-dir and --temp-dir (and write to /dev/null). With
neither, nothing is writable, which is the lock for a read-only query. It does
not limit what may be read; the prelude does that.

  Linux   Landlock, the kernel's own sandbox (Linux 5.13 or later, when the
          kernel has it switched on). Applied to this process, then the
          command is started in its place, so the lock covers it and every
          process it starts. Below Landlock ABI 3 (Linux before 6.2) the lock
          does not cover truncating a file by name (truncate(2)); DuckDB
          truncates only a file it has opened for writing, which the lock
          refuses, so a query cannot reach that gap.
  macOS   sandbox-exec, the system's own sandbox, with a profile that denies
          every file write outside the named folders.
  Windows Not supported: sql_guard.py reads only a path that starts with / as
          absolute and refuses a drive path such as C:\\data, so it refuses
          every query there. The wrapper refuses to run, with or without
          --without-os-lock, until the guard accepts drive paths.
  Other   No lock is available, and the wrapper refuses to run.

--without-os-lock is only for a Linux kernel without Landlock, and is refused
everywhere else. It runs the command with no write lock: DuckDB may then write
every folder it may read, the input folders included, so the only thing that
keeps a query out of an input folder is sql_guard.py refusing that query file
before it runs. DuckDB's own settings still keep reads and writes inside the
folders the prelude names.

It reads no data file and runs no SQL itself. A shell redirect such as
> result.csv is opened by the shell before this wrapper starts, so it is not
affected.

Usage:
  run_locked.py [--write-dir DIR] [--temp-dir DIR] -- COMMAND [ARG ...]
  run_locked.py --check
  run_locked.py --without-os-lock [--write-dir DIR] -- COMMAND [ARG ...]
      (a Linux kernel without Landlock only)

Exit status: the command's own status; 3 a refused option (--without-os-lock
where it does not apply among them); 4 no write lock is available here, or
this is Windows.
"""

import argparse
import ctypes
import ctypes.util
import os
import struct
import sys
from pathlib import Path

EXIT_REFUSED = 3
EXIT_NO_LOCK = 4
SANDBOX_EXEC = "/usr/bin/sandbox-exec"

# Landlock (include/uapi/linux/landlock.h). The three system call numbers are the
# same on every architecture Linux shares one table for, x86_64 and arm64 among them.
SYS_LANDLOCK_CREATE_RULESET = 444
SYS_LANDLOCK_ADD_RULE = 445
SYS_LANDLOCK_RESTRICT_SELF = 446
LANDLOCK_CREATE_RULESET_VERSION = 1 << 0
LANDLOCK_RULE_PATH_BENEATH = 1
PR_SET_NO_NEW_PRIVS = 38

ACCESS_FS_WRITE_FILE = 1 << 1
ACCESS_FS_REMOVE_DIR = 1 << 4
ACCESS_FS_REMOVE_FILE = 1 << 5
ACCESS_FS_MAKE_CHAR = 1 << 6
ACCESS_FS_MAKE_DIR = 1 << 7
ACCESS_FS_MAKE_REG = 1 << 8
ACCESS_FS_MAKE_SOCK = 1 << 9
ACCESS_FS_MAKE_FIFO = 1 << 10
ACCESS_FS_MAKE_BLOCK = 1 << 11
ACCESS_FS_MAKE_SYM = 1 << 12
ACCESS_FS_REFER = 1 << 13      # ABI 2
ACCESS_FS_TRUNCATE = 1 << 14   # ABI 3

WRITE_RIGHTS_ABI1 = (ACCESS_FS_WRITE_FILE | ACCESS_FS_REMOVE_DIR | ACCESS_FS_REMOVE_FILE
                     | ACCESS_FS_MAKE_CHAR | ACCESS_FS_MAKE_DIR | ACCESS_FS_MAKE_REG
                     | ACCESS_FS_MAKE_SOCK | ACCESS_FS_MAKE_FIFO | ACCESS_FS_MAKE_BLOCK
                     | ACCESS_FS_MAKE_SYM)


class Refused(Exception):
    pass


class NoLock(Exception):
    pass


def ruleset_attr(handled):
    """struct landlock_ruleset_attr, first field only: the kernel accepts the shorter
    struct of an older ABI."""
    return ctypes.create_string_buffer(struct.pack("=Q", handled), 8)


def path_beneath_attr(allowed, fd):
    """struct landlock_path_beneath_attr, which the kernel declares packed: 12 bytes."""
    return ctypes.create_string_buffer(struct.pack("=Qi", allowed, fd), 12)


def clean_folder(raw, what):
    if not raw or any(ord(c) < 32 or ord(c) == 127 for c in raw):
        raise Refused(f"{what}: the path is empty or holds a control character")
    if not raw.startswith("/"):
        raise Refused(f"{what}: the path must be absolute")
    resolved = Path(os.path.realpath(raw))
    if resolved == Path("/"):
        raise Refused(f"{what}: the filesystem root is not allowed")
    if not resolved.is_dir():
        raise Refused(f"{what}: must be an existing folder: {resolved}")
    return resolved


def landlock_abi(libc):
    libc.syscall.restype = ctypes.c_long
    abi = libc.syscall(ctypes.c_long(SYS_LANDLOCK_CREATE_RULESET), ctypes.c_void_p(None),
                       ctypes.c_size_t(0), ctypes.c_long(LANDLOCK_CREATE_RULESET_VERSION))
    return abi if abi > 0 else 0


def libc_handle():
    name = ctypes.util.find_library("c")
    return ctypes.CDLL(name or None, use_errno=True)


WINDOWS_REFUSAL = ("Windows is not supported: sql_guard.py reads only a path that starts with / as "
                   "absolute and refuses a drive path such as C:\\data, so it would refuse every query. "
                   "Nothing ran.")


def is_windows():
    return sys.platform == "win32"


def lock_name():
    """Which lock this machine offers, or None."""
    if is_windows():
        return None
    if sys.platform.startswith("linux"):
        try:
            abi = landlock_abi(libc_handle())
        except (OSError, AttributeError):
            return None
        return f"landlock (ABI {abi})" if abi else None
    if sys.platform == "darwin" and os.access(SANDBOX_EXEC, os.X_OK):
        return "sandbox-exec"
    return None


def apply_landlock(writable):
    """Restrict this process, and everything it starts, to writing inside the given
    folders. Reads are not handled, so they stay as they were."""
    libc = libc_handle()
    abi = landlock_abi(libc)
    if not abi:
        raise NoLock("Landlock is not available in this kernel")
    handled = WRITE_RIGHTS_ABI1
    if abi >= 2:
        handled |= ACCESS_FS_REFER
    if abi >= 3:
        handled |= ACCESS_FS_TRUNCATE
    file_rights = handled & (ACCESS_FS_WRITE_FILE | ACCESS_FS_TRUNCATE)

    attr = ruleset_attr(handled)
    ruleset = libc.syscall(ctypes.c_long(SYS_LANDLOCK_CREATE_RULESET), attr,
                           ctypes.c_size_t(8), ctypes.c_long(0))
    if ruleset < 0:
        raise NoLock(f"landlock_create_ruleset failed: {os.strerror(ctypes.get_errno())}")
    try:
        rules = [(folder, handled) for folder in writable] + [(Path("/dev/null"), file_rights)]
        for path, rights in rules:
            fd = os.open(str(path), os.O_PATH | os.O_CLOEXEC)
            try:
                beneath = path_beneath_attr(rights, fd)
                done = libc.syscall(ctypes.c_long(SYS_LANDLOCK_ADD_RULE), ctypes.c_long(ruleset),
                                    ctypes.c_long(LANDLOCK_RULE_PATH_BENEATH), beneath,
                                    ctypes.c_long(0))
                if done != 0:
                    raise NoLock(f"landlock_add_rule failed for {path}: {os.strerror(ctypes.get_errno())}")
            finally:
                os.close(fd)
        if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
            raise NoLock(f"prctl(NO_NEW_PRIVS) failed: {os.strerror(ctypes.get_errno())}")
        if libc.syscall(ctypes.c_long(SYS_LANDLOCK_RESTRICT_SELF), ctypes.c_long(ruleset), ctypes.c_long(0)) != 0:
            raise NoLock(f"landlock_restrict_self failed: {os.strerror(ctypes.get_errno())}")
    finally:
        os.close(ruleset)


def sbpl_string(path):
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


def seatbelt_profile(writable):
    """Allow everything except a file write outside the named folders and /dev/null."""
    keep = " ".join([f"(require-not (subpath {sbpl_string(p)}))" for p in writable]
                    + ['(require-not (literal "/dev/null"))'])
    return f"(version 1)\n(allow default)\n(deny file-write* (require-all {keep}))\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in argv:
        split = argv.index("--")
        own, command = argv[:split], argv[split + 1:]
    else:
        own, command = argv, []
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write-dir", action="append", default=[], help="a folder the command may write (repeat)")
    parser.add_argument("--temp-dir", help="the spill folder named in the prelude, writable too")
    parser.add_argument("--check", action="store_true", help="say which lock this machine offers")
    parser.add_argument("--without-os-lock", action="store_true", help="run with no write lock at all")
    args = parser.parse_args(own)

    if is_windows():
        if args.check:
            print("write lock: none; " + WINDOWS_REFUSAL.replace(" Nothing ran.", ""))
        else:
            sys.stderr.write(f"refused: {WINDOWS_REFUSAL}\n")
        return EXIT_NO_LOCK
    if args.check:
        name = lock_name()
        print(f"write lock: {name}" if name else "write lock: none available on this machine")
        return 0 if name else EXIT_NO_LOCK
    try:
        if not command:
            raise Refused("name the command to run after --")
        writable = [clean_folder(d, "--write-dir") for d in args.write_dir]
        if args.temp_dir:
            writable.append(clean_folder(args.temp_dir, "--temp-dir"))
        if args.without_os_lock:
            if not sys.platform.startswith("linux"):
                raise Refused("--without-os-lock is only for a Linux kernel without Landlock, "
                              f"not for {sys.platform}")
            name = lock_name()
            if name:
                raise Refused(f"--without-os-lock is only for a Linux kernel without Landlock, "
                              f"and this one has {name}; run without the option")
    except Refused as err:
        sys.stderr.write(f"refused: {err}\n")
        return EXIT_REFUSED

    if args.without_os_lock:
        sys.stderr.write("run_locked: no write lock. DuckDB may write every folder it may read, the input "
                         "folders included; only sql_guard.py, run on this query file first, keeps a "
                         "query out of an input folder\n")
        os.execvp(command[0], command)
    try:
        if sys.platform.startswith("linux"):
            apply_landlock(writable)
            os.execvp(command[0], command)
        if sys.platform == "darwin" and os.access(SANDBOX_EXEC, os.X_OK):
            os.execv(SANDBOX_EXEC, [SANDBOX_EXEC, "-p", seatbelt_profile(writable), *command])
        raise NoLock(f"no write lock is available on {sys.platform}")
    except NoLock as err:
        hint = ""
        if sys.platform.startswith("linux"):
            hint = (" On a Linux kernel without Landlock, --without-os-lock runs the command with no "
                    "write lock, so that only sql_guard.py keeps writes out of the input folders.")
        sys.stderr.write(f"refused: {err}. Nothing ran.{hint}\n")
        return EXIT_NO_LOCK


if __name__ == "__main__":
    sys.exit(main())
