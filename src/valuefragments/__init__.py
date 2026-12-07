"""Identifier file for package and building namespace."""

__lazy_modules__: list[str] = [
    "logging",
    "valuetyping",
    ".contextmanagers",
    ".decorators",
    ".helpers",
    ".mathhelpers",
    ".moduletools",
    ".continued_fraction",
]
import logging

from .contextmanagers import LinuxTimeCM, NoOutput, TimingCM
from .continued_fraction import (
    ContinuedFraction,
    continued_fraction,
    continued_fraction_show,
    continued_fraction_val,
)
from .decorators import (
    linuxtime,
    logdecorate,
    memoize,
    portable_timing,
    retry,
    timing_process_time,
    timing_thread_time,
    timing_wall,
)
from .helpers import (  # pylint: disable=E0401,E0402 # noqa: W0401,W0611
    basic_auth,
    closeifrunningloky,
    eprint,
    file_exists_current,
    filecache,
    getselectedhreflinks,
    hashfile,
    int2bin,
    pi_for_cpu_load,
    recurse_files_in_folder,
    run_grouped,
    setuplogger,
    thread_native_id_filter,
)
from .mathhelpers import (
    easybisect,
    intp,
    polyroot,
    probneeds,
    probneeds_new,
    probneeds_rec,
)
from .moduletools import moduleexport

# <https://docs.python.org/3/howto/logging.html#library-config>
thevaluefragmentslogger: logging.Logger = logging.getLogger(name=__name__)
thevaluefragmentslogger.addHandler(hdlr=logging.NullHandler())
thevaluefragmentslogger.debug(msg="valuefragments __init__")
__all__: list[str] = [
    #    "backgroundme",
    "basic_auth",
    "closeifrunningloky",
    "continued_fraction",
    "continued_fraction_show",
    "continued_fraction_val",
    "ContinuedFraction",
    "easybisect",
    "eprint",
    "file_exists_current",
    "filecache",
    "getselectedhreflinks",
    "hashfile",
    "int2bin",
    "intp",
    "linuxtime",
    "LinuxTimeCM",
    "logdecorate",
    "memoize",
    "moduleexport",
    "NoOutput",
    "pi_for_cpu_load",
    "polyroot",
    "portable_timing",
    "probneeds",
    "probneeds_new",
    "probneeds_rec",
    "recurse_files_in_folder",
    "retry",
    "run_grouped",
    "setuplogger",
    "timing_process_time",
    "timing_thread_time",
    "timing_wall",
    "TimingCM",
    "thread_native_id_filter",
]
