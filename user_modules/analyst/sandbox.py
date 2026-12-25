# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 14:30 +08:00 harness:Claude
"""The locked-down process that runs the AI's Python. It stays open between runs, so a chat keeps its variables.

After a first "ready" line, each {"code", "timeout"} line on stdin gets one {"ok", "stdout", "stderr", "marks"} line on stdout."""

import ast
import builtins
import contextlib
import ctypes  # loaded before the lock: numpy, pandas and scipy import it, and it cannot load afterwards
import importlib.util
import io
import json
import linecache
import logging
import math
import os
import platform
import signal
import struct
import sys
import traceback

try:
    import resource
except ImportError:
    resource = None

MAX_OUTPUT_CHARS = 16000
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_AUTO_PLOTS = 6
MAX_MARKS_PER_RUN = 3000

# Only a clearer message for the AI. What these could do is refused by the audit hook and the kernel below.
UNAVAILABLE_IMPORTS = {
    "requests", "aiohttp", "httpx", "websockets", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc",
    "paramiko", "subprocess", "multiprocessing", "ctypes", "cffi", "pty", "webbrowser", "pip", "ensurepip", "venv",
}
BLOCKED_EVENTS = (
    "socket.", "ctypes.", "subprocess.", "pty.", "webbrowser.", "os.system", "os.exec", "os.fork", "os.posix_spawn",
    "os.spawn", "os.startfile", "os.kill", "os.symlink", "os.link", "signal.pthread_kill",
)
READ_EVENTS = {"os.listdir", "os.scandir"}
WRITE_EVENTS = {
    "os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.chmod", "os.chown", "os.truncate", "sqlite3.connect",
}
SYSTEM_READS = ("/usr/share", "/usr/lib", "/lib", "/lib64", "/etc/fonts", "/etc/localtime", "/etc/ld.so.cache", "/etc/mime.types", "/proc/cpuinfo")
CHINESE_FONTS = (
    "Noto Sans CJK SC", "Noto Sans SC", "Noto Sans CJK JP", "Source Han Sans SC", "WenQuanYi Zen Hei", "WenQuanYi Micro Hei",
    "Microsoft YaHei", "SimHei", "PingFang SC", "Hiragino Sans GB", "Arial Unicode MS",
)


def limit_memory(max_mem_mb):
    if resource is None:
        return
    # Cap writable data/heap rather than virtual address space so numpy/matplotlib shared libs load cleanly
    limits = {resource.RLIMIT_FSIZE: MAX_FILE_BYTES, resource.RLIMIT_DATA: max_mem_mb * 1024 * 1024}
    for kind, limit in limits.items():
        with contextlib.suppress(OSError, ValueError):
            resource.setrlimit(kind, (limit, limit))


def limit_cpu(timeout_sec):
    """End a thread that keeps working after its run. The runner stops anything slower than the time limit."""
    if resource is None:
        return
    with contextlib.suppress(OSError, ValueError):
        used = int(sum(os.times()[:2]))
        resource.setrlimit(resource.RLIMIT_CPU, (used + timeout_sec * 2 + 5, resource.getrlimit(resource.RLIMIT_CPU)[1]))


def check(failed, problem):
    if failed:
        raise OSError(ctypes.get_errno(), problem)


def lock_files(libc, work_root, readable):
    """Let the Linux kernel enforce the file, program and TCP limits, so C libraries are covered too."""
    create_ruleset, add_rule, restrict_self = 444, 445, 446
    version = libc.syscall(create_ruleset, None, 0, 1)
    if version < 1:
        return
    execute, write_file, read_file, read_dir, truncate = 1, 2, 4, 8, 1 << 14
    devices_sockets_and_links = 1 << 6 | 1 << 9 | 1 << 10 | 1 << 11 | 1 << 12
    rights = (1 << 13) - 1
    if version >= 2:
        rights |= 1 << 13
    if version >= 3:
        rights |= truncate

    class Ruleset(ctypes.Structure):
        _fields_ = [("files", ctypes.c_uint64), ("tcp", ctypes.c_uint64), ("scopes", ctypes.c_uint64)]

    class PathRule(ctypes.Structure):
        _pack_ = 1
        _fields_ = [("rights", ctypes.c_uint64), ("directory", ctypes.c_int32)]

    ruleset = Ruleset(rights, 3 if version >= 4 else 0, 3 if version >= 6 else 0)
    size = 24 if version >= 6 else 16 if version >= 4 else 8
    ruleset_fd = libc.syscall(create_ruleset, ctypes.byref(ruleset), size, 0)
    check(ruleset_fd < 0, "Could not create the sandbox")
    grants = {root: read_file | read_dir for root in readable}
    grants[work_root] = rights & ~(execute | devices_sockets_and_links)
    grants[os.devnull] = read_file | write_file
    for path, allowed in grants.items():
        if not os.path.isdir(path):
            allowed &= read_file | write_file | truncate
        path_fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        rule = PathRule(allowed, path_fd)
        failed = libc.syscall(add_rule, ruleset_fd, 1, ctypes.byref(rule), 0)
        os.close(path_fd)
        check(failed, f"Could not allow {path} in the sandbox")
    check(libc.syscall(restrict_self, ruleset_fd, 0), "Could not start the sandbox")
    os.close(ruleset_fd)


def lock_sockets(libc):
    """Landlock covers TCP only. Refuse every socket, and io_uring, which could open one."""
    audit_arch, socket_call = {"x86_64": (0xC000003E, 41), "aarch64": (0xC00000B7, 198)}.get(platform.machine(), (0, 0))
    if not socket_call:
        return
    load, if_equal, if_at_least, answer = 0x20, 0x15, 0x35, 0x06
    io_uring_setup, other_abi, refuse, allow = 425, 0x40000000, 0x00050000 | 13, 0x7FFF0000
    steps = [
        (load, 0, 0, 4), (if_equal, 0, 5, audit_arch),
        (load, 0, 0, 0), (if_at_least, 3, 0, other_abi), (if_equal, 2, 0, socket_call), (if_equal, 1, 0, io_uring_setup),
        (answer, 0, 0, allow), (answer, 0, 0, refuse),
    ]
    program = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *step) for step in steps))
    header = ctypes.create_string_buffer(struct.pack("HP", len(steps), ctypes.addressof(program)))
    set_seccomp, filter_mode = 22, 2
    check(libc.prctl(set_seccomp, filter_mode, header), "Could not switch off the network")


def lock(work_root, readable):
    if sys.platform.startswith("linux"):
        libc = ctypes.CDLL(None, use_errno=True)
        no_new_privileges = 38
        check(libc.prctl(no_new_privileges, 1, 0, 0, 0), "Could not start the sandbox")
        lock_files(libc, work_root, readable)
        lock_sockets(libc)

    realpath, fsdecode, separator, devnull = os.path.realpath, os.fsdecode, os.sep, os.devnull
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

    def inside(path, roots):
        return any(path == root or path.startswith(root.rstrip(separator) + separator) for root in roots)

    def guard(event, args):
        if event.startswith(BLOCKED_EVENTS):
            raise PermissionError(f"'{event}' is disabled in the Analyst sandbox.")
        if event == "open":
            writing = bool((args[2] or 0) & write_flags)
        elif event in WRITE_EVENTS:
            writing = True
        elif event in READ_EVENTS:
            writing = False
        else:
            return
        paths = args[:2] if event == "os.rename" else args[:1]
        for raw in paths:
            if not isinstance(raw, (str, bytes, os.PathLike)) or raw in (devnull, ":memory:"):
                continue
            path = realpath(fsdecode(raw))
            if writing and not inside(path, (work_root,)):
                raise PermissionError("Writing outside the sandbox working directory is blocked.")
            if not writing and not inside(path, readable):
                raise PermissionError(f"Reading '{path}' is blocked in the Analyst sandbox.")

    # Unlike a patched open(), an audit hook also sees pathlib, io and os.open, and cannot be removed.
    sys.addaudithook(guard)


def explain_unavailable_imports(namespace):
    real_import = builtins.__import__

    def checked_import(name, globals=None, locals=None, fromlist=(), level=0):
        root = name.partition(".")[0]
        if root in UNAVAILABLE_IMPORTS and globals is namespace:
            raise ImportError(f"Module '{root}' is disabled in the Analyst sandbox.")
        return real_import(name, globals, locals, fromlist, level)

    builtins.__import__ = checked_import


def load_chart_marks():
    """The folder of this file is out of reach once the sandbox is locked."""
    spec = importlib.util.spec_from_file_location("chart_marks", os.path.join(os.path.dirname(os.path.abspath(__file__)), "chart_marks.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def picture_area(figure, options):
    """The part of the figure that savefig() keeps, in inches."""
    from matplotlib import rcParams
    from matplotlib.transforms import Bbox
    area = options.get("bbox_inches", rcParams["savefig.bbox"])
    if area != "tight":
        return area or Bbox.from_bounds(0, 0, *figure.get_size_inches())
    margin = options.get("pad_inches", rcParams["savefig.pad_inches"])
    return figure.get_tightbbox(bbox_extra_artists=options.get("bbox_extra_artists")).padded(margin)


def prepare_plots(chart_marks, marks):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure
    from matplotlib.font_manager import FontProperties, fontManager

    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.show = lambda *args, **options: None
    plain_savefig, plain_set_family = Figure.savefig, FontProperties.set_family
    installed = {font.name for font in fontManager.ttflist}
    fallback = [name for name in CHINESE_FONTS if name in installed][:1]

    def savefig(figure, target, *args, **options):
        plain_savefig(figure, target, *args, **options)
        figure.is_saved = str(target).lower().endswith(".png")
        if figure.is_saved:
            # a chart without them is still a chart
            with contextlib.suppress(Exception):
                figure.draw_without_rendering()
                marks[os.path.basename(target)] = chart_marks.read_marks(figure, picture_area(figure, options))

    def set_family(properties, family):
        families = matplotlib.rcParams["font.family"] if family is None else family
        plain_set_family(properties, [*([families] if isinstance(families, str) else families), *fallback])

    Figure.savefig, FontProperties.set_family = savefig, set_family
    return plt


def save_open_figures(plt, output_dir):
    for number in plt.get_fignums()[:MAX_AUTO_PLOTS]:
        figure = plt.figure(number)
        if figure.get_axes() and not getattr(figure, "is_saved", False):
            background = figure.get_facecolor()
            figure.savefig(os.path.join(output_dir, f"figure_{number}.png"), dpi=160, bbox_inches="tight",
                           facecolor=background if background[3] else "#FFFFFF")
    plt.close("all")


def execute(source, name, namespace):
    """Run the code and, like a notebook, show the value of its last line."""
    linecache.cache[name] = (len(source), None, source.splitlines(keepends=True), name)
    tree = ast.parse(source, name)
    last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    exec(compile(tree, name, "exec"), namespace)
    if last:
        value = eval(compile(ast.Expression(last.value), name, "eval"), namespace)
        if value is not None and not type(value).__module__.startswith("matplotlib"):
            print(repr(value))


def shorten(text):
    return text if len(text) <= MAX_OUTPUT_CHARS else text[:MAX_OUTPUT_CHARS] + f"\n[cut after {MAX_OUTPUT_CHARS:,} characters]"


def keep_some(marks):
    share = MAX_MARKS_PER_RUN // max(1, len(marks))
    return {name: found[::-(-len(found) // share) or 1] for name, found in marks.items()}


def main():
    work_dir, max_mem_mb = os.path.realpath(sys.argv[1]), int(sys.argv[2])
    font_cache, output_dir = os.environ["MPLCONFIGDIR"], os.path.join(work_dir, "outputs")
    commands, results = os.fdopen(os.dup(0), "rb"), os.fdopen(os.dup(1), "wb")
    nothing = os.open(os.devnull, os.O_RDWR)
    for standard in (0, 1, 2):
        os.dup2(nothing, standard)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    os.chdir(work_dir)
    if not os.listdir(font_cache):
        with contextlib.suppress(ImportError):
            import matplotlib.font_manager  # noqa: F401 - writes the list of fonts, which the lock would stop

    readable = [work_dir, font_cache, sys.prefix, sys.base_prefix, *filter(None, sys.path), *SYSTEM_READS]
    if os.name == "nt":
        readable.append(os.path.join(os.environ["SYSTEMROOT"], "Fonts"))
    chart_marks = load_chart_marks()
    limit_memory(max_mem_mb)
    lock(work_dir, {os.path.realpath(path) for path in readable if os.path.exists(path)})

    namespace = {
        "__name__": "__main__", "INPUT_DIR": os.path.join(work_dir, "inputs"), "OUTPUT_DIR": output_dir, "math": math,
    }
    os.environ.update(INPUT_DIR=namespace["INPUT_DIR"], OUTPUT_DIR=output_dir)
    explain_unavailable_imports(namespace)

    results.write(b"ready\n")
    results.flush()
    plt, marks = None, {}
    for number, line in enumerate(commands, 1):
        command = json.loads(line)
        source, printed, errors, ok = command["code"], io.StringIO(), io.StringIO(), False
        marks.clear()
        limit_cpu(command["timeout"])
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(errors):
            try:
                signal.signal(signal.SIGINT, signal.default_int_handler)
                if plt is None and any(word in source for word in ("plot", "plt", "seaborn")):
                    plt = prepare_plots(chart_marks, marks)
                execute(source, f"<run {number}>", namespace)
                if plt:
                    save_open_figures(plt, output_dir)
                ok = True
            except SystemExit as leaving:
                ok = not leaving.code
            except BaseException as error:
                steps = error.__traceback__
                while steps and not steps.tb_frame.f_code.co_filename.startswith("<run "):
                    steps = steps.tb_next
                traceback.print_exception(type(error), error, steps)
            finally:
                signal.signal(signal.SIGINT, signal.SIG_IGN)
        reply = {"ok": ok, "stdout": shorten(printed.getvalue()), "stderr": shorten(errors.getvalue()), "marks": keep_some(marks)}
        results.write(json.dumps(reply).encode() + b"\n")
        results.flush()


if __name__ == "__main__":
    main()
