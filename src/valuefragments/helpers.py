"""Helper functions and code snippets which are not decorators."""

from __future__ import annotations

__all__: list[str] = []

import threading
import traceback
from asyncio import Task as asyncio_Task
from asyncio import TaskGroup as asyncio_TaskGroup
from asyncio import get_running_loop as asyncio_get_running_loop
from asyncio import to_thread as asyncio_to_thread
from base64 import b64encode as base64_b64encode
from concurrent.futures import (
    Executor,
    ProcessPoolExecutor,
    ThreadPoolExecutor,
)
from hashlib import file_digest as hashlib_file_digest
from importlib.util import find_spec as importlib_util_find_spec
from io import IOBase
from logging import DEBUG as logging_DEBUG
from logging import INFO as logging_INFO
from logging import FileHandler as logging_FileHandler
from logging import Formatter as logging_Formatter
from logging import Logger as logging_Logger
from logging import LogRecord as logging_LogRecord
from logging import getLogger as logging_getLogger
from math import floor, log2
from os import getpid as os_getpid
from os import path as os_path
from os import walk as os_walk
from random import seed as random_seed
from random import uniform as random_uniform
from shutil import copyfileobj
from string import ascii_letters, digits
from sys import stderr as sys_stderr
from time import time as time_time
from types import ModuleType
from warnings import warn

from requests import Response as requests_Response
from requests import exceptions as requests_exceptions
from requests import get as requests_get

from .moduletools import moduleexport
from .valuetyping import (
    IO,
    Any,
    Callable,
    Generator,
    Literal,
    Protocol,
    SupportsAbs,
    TypedDict,
    TypeVar,
)

# Fallback, falls ein Formatter %(thread_native)d nutzt,
# aber der Filter unten einmal nicht dranhängt.
# Ohne das crasht logging mit KeyError statt zu loggen.
if not hasattr(logging_LogRecord, "thread_native"):
    logging_LogRecord.thread_native = 0  # type: ignore[attr-defined]

Tinput = TypeVar("Tinput")
Toutput = TypeVar("Toutput", bound=SupportsAbs[Any])
thelogger: logging_Logger = logging_getLogger(__name__)


def module_exists(module_name: str) -> bool:
    """Return True if the module can be found, False otherwise."""
    return importlib_util_find_spec(module_name) is not None


class Printable(Protocol):  # pylint: disable=too-few-public-methods
    """Typing Protocol for objects with __str__ method."""

    def __str__(self: Printable) -> str:
        """Just the stringification."""
        ...  # pylint: disable=unnecessary-ellipsis


_FunCallResultT = TypeVar("_FunCallResultT")


@moduleexport
def int2bin(number: int, digits: int) -> str:
    """String with binary representation of number without 0b."""
    # following <https://stackoverflow.com/a/75668709>
    return f"{number:b}".zfill(digits)


@moduleexport
def file_exists_current(
    filepathname: str, max_age_seconds: int = 60 * 60 * 24 * 7
) -> bool:
    """Check if given file exists and is not older than max_age_seconds."""
    return (
        os_path.exists(filepathname)
        and time_time() - os_path.getmtime(filepathname) < max_age_seconds
    )


@moduleexport
def filecache(
    filepathname: str,
    genupdmeth: Callable[[], IOBase],
    procmeth: Callable[[str], _FunCallResultT],
    max_age_seconds: int = 60 * 60 * 24 * 7,
) -> _FunCallResultT:
    """Check if cachefile exists and current. Updates if necessary. Returns processed content."""
    if not file_exists_current(filepathname, max_age_seconds):
        with open(filepathname, "wb") as thefile:
            with genupdmeth() as thesrc:
                copyfileobj(thesrc, thefile)
        thelogger.info("File %s refreshed.", filepathname)
    return procmeth(filepathname)


@moduleexport
def thread_native_id_filter(record: logging_LogRecord) -> bool:
    """Inject thread_native_id into log records for the formatter."""
    # setattr statt record.thread_native = ... :
    # LogRecord hat kein thread_native-Feld, mypy strict meckert sonst.
    setattr(record, "thread_native", threading.get_native_id())
    return True


@moduleexport
def pi_for_cpu_load(
    numiter: int = 10**7,
    theseed: None | int | float | str | bytes | bytearray = None,
) -> float:
    """Calculate pi by simulation just for CPU-load."""
    random_seed(theseed)
    n_all: int = 0
    n_in: int = 0
    for _ in range(numiter):
        _x: float = random_uniform(0, 1)
        _y: float = random_uniform(0, 1)
        n_all += 1
        if _x**2 + _y**2 < 1:
            n_in += 1
    return 4 * n_in / n_all


@moduleexport
def recurse_files_in_folder(thebasepath: str) -> Generator[str, None, None]:
    """Recursively return paths for all files in basepath."""
    for root, _dirs, files in os_walk(thebasepath, topdown=False):
        for filename in files:
            yield os_path.join(root, filename)


@moduleexport
def basic_auth(
    user: str,
    passw: str,
) -> str:
    """Build String for Basic AUTH."""
    # Authorization token: we need to base64 encode it
    # and then decode it to ascii as python 3 stores it as a byte string
    return "Basic " + base64_b64encode(f"{user}:{passw}".encode("utf-8")).decode(
        "ascii"
    )


@moduleexport
class HumanReadAble(int):
    """Int-like with print in human readable scales."""

    def __new__(
        cls,
        __x,
        __baseunit: str = "B",
    ) -> HumanReadAble:
        """Build an int object by the super class."""
        return super().__new__(cls, __x)

    def __init__(
        self,
        __x,
        __baseunit: str = "B",
    ) -> None:
        """Take int value, optional unit and prepare scaling."""
        self.unit: str = __baseunit
        # log2(negativ / 0) ist undefiniert -> 0 als Fallback
        self.scaler: int = 1 + floor(log2(self / 1000) / 10) if self > 0 else 0
        super().__init__()

    def __format__(self, format_spec: str = ".3f") -> str:
        """Implement format-method human readable."""
        # <https://en.wikipedia.org/wiki/Binary_prefix#Specific_units_of_IEC_60027-2_A.2_and_ISO.2FIEC_80000>
        scalerdict: dict[int, str] = {
            1: "Ki",
            2: "Mi",
            3: "Gi",
            4: "Ti",
            5: "Pi",
            6: "Ei",
            7: "Zi",
            8: "Yi",
        }
        return (
            f"{self / (1024**self.scaler):{format_spec}} "
            f"{scalerdict.get(self.scaler, '')}{self.unit}"
        )

    def __str__(self) -> str:
        """Show scaled readable value."""
        return self.__format__()

    def __repr__(self) -> str:
        """Show how to recreate object."""
        return f"{self.__class__.__name__}({super().__repr__()})"


KwargsForPrint = TypedDict(
    "KwargsForPrint",
    {"sep": str, "end": str, "file": IO[str], "flush": bool},
    total=False,
)


@moduleexport
def closeifrunningloky() -> None:
    """Check if any (loky) backend is still open and if, close."""
    try:
        # pylint: disable=import-outside-toplevel
        from joblib.externals.loky import get_reusable_executor  # type: ignore
    except ModuleNotFoundError:
        pass
    else:
        get_reusable_executor().shutdown()


async def to_inner_task(
    funcall: Callable[[], _FunCallResultT],
    the_executor: Executor | None = None,
) -> _FunCallResultT:
    """Build FUTURE from funcall and convert to CORO."""
    return await asyncio_get_running_loop().run_in_executor(the_executor, funcall)


@moduleexport
def eprint(*args: Printable, **_kwargs: KwargsForPrint) -> None:
    """Print to stderr and ignores kwargs."""
    print(*args, file=sys_stderr)


@moduleexport
def exists_variable(varname: str) -> bool:
    """Check if variable is in use - global or local.

    Hinweis: locals() ist in einer Funktion immer leer,
    praktisch prüft das also nur globals().
    """
    return varname in globals() or varname in locals()


try:
    from icecream import ic  # pylint: disable=import-outside-toplevel
except ImportError:

    def ic(*firsts: Any, last: Any = None, **_kwargs: KwargsForPrint) -> Any:
        """Just in case icecream is not available: For logging purposes."""
        return (*firsts, last) if last and firsts else last

finally:
    # Egal ob icecream da ist oder der Fallback greift: einmal in __all__
    if "ic" not in __all__:
        __all__.append("ic")

if module_exists("psutil"):
    from psutil import WINDOWS, Process  # pylint: disable=import-outside-toplevel

    @moduleexport
    def backgroundme() -> None:
        """Give this process background priority."""
        if WINDOWS:
            try:
                # <https://archive.is/peWej#PROCESS_MODE_BACKGROUND_BEGIN>
                Process().nice(0x00100000)  # PROCESS_MODE_BACKGROUND_BEGIN
            except OSError as theerr:
                if getattr(theerr, "winerror", None) == 402:
                    thelogger.info("Prozess was already in background mode.")
                else:
                    thelogger.exception("Could not set background priority.")
        else:
            Process().nice(19)

else:
    thelogger.warning("psutil is not available, backgroundme() disabled.")


@moduleexport
def hashfile(filename: str, chunklen: int = 128 * 2**12) -> str:
    """Return md5 hash for file.

    MD5 hier nur zur Datei-Identifikation, nicht für Security.
    chunklen wird von file_digest ignoriert, bleibt aus Kompatibilität.
    """
    del chunklen
    with open(filename, "rb") as thefile:
        # nosec - md5 only for file identification, not for security
        file_hash = hashlib_file_digest(thefile, "md5")
    # deepcode ignore InsecureHash: for file identification
    return file_hash.hexdigest()


try:
    # noinspection PyUnresolvedReferences
    from cpu_load_generator import (  # pylint: disable=import-outside-toplevel
        load_all_cores,
        load_single_core,
    )
except ImportError:
    pass
else:

    @moduleexport
    def loadonecore(
        loadduration: int = 10, loadedcore: int = 0, theload: float = 0.5
    ) -> None:
        """Generate load on one given core."""
        load_single_core(
            core_num=loadedcore,
            duration_s=loadduration,
            target_load=theload,
        )

    @moduleexport
    def loadallcores(loadduration: int = 10, theload: float = 0.5) -> None:
        """Just a helper function to generate load on all cores."""
        load_all_cores(duration_s=loadduration, target_load=theload)


@moduleexport
def stringtovalidfilename(inputstring: str) -> str:
    """Return only valid characters of string for use in filenames.

    Easy solution by exclusion of maybe strange or forbidden characters
    <https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file#:~:text=Use%20any%20character,does%20not%20allow.>
    """
    return "".join(thechar for thechar in inputstring if thechar not in '<>&:"\\/|?*%$')


@moduleexport
def stringtovalidfilename2(inputstring: str) -> str:
    """Return only valid characters of string for use in filenames."""
    return "".join(
        thechar for thechar in inputstring if thechar in f"-_.{ascii_letters}{digits}"
    )


HowType = Literal["tpe", "ppe", "thread"]


@moduleexport
async def run_grouped(
    the_functioncalls: list[Callable[[], _FunCallResultT]],
    how: HowType = "thread",
) -> list[_FunCallResultT]:
    """Execute funcalls async by given method."""
    match how:
        case "thread":
            async with asyncio_TaskGroup() as the_task_group:
                all_tasks: list[asyncio_Task[_FunCallResultT]] = [
                    the_task_group.create_task(asyncio_to_thread(funcall))
                    for funcall in the_functioncalls
                ]
            return [ready_task.result() for ready_task in all_tasks]
        case "ppe":
            with ProcessPoolExecutor() as executor:
                async with asyncio_TaskGroup() as the_task_group:
                    all_tasks = [
                        the_task_group.create_task(to_inner_task(funcall, executor))
                        for funcall in the_functioncalls
                    ]
            return [ready_task.result() for ready_task in all_tasks]
        case "tpe":
            with ThreadPoolExecutor() as executor:
                async with asyncio_TaskGroup() as the_task_group:
                    all_tasks = [
                        the_task_group.create_task(to_inner_task(funcall, executor))
                        for funcall in the_functioncalls
                    ]
            return [ready_task.result() for ready_task in all_tasks]
        case _:
            raise ValueError(
                f"how was {how!r} but needs to be one of " "{'thread', 'tpe', 'ppe'}."
            )


@moduleexport
async def run_calls_in_executor(
    the_functioncalls: list[Callable[[], _FunCallResultT]],
    the_executor: Executor,
) -> list[asyncio_Task[_FunCallResultT]]:
    """Place functioncalls in given executor."""
    warn(
        "Will be removed from v0.4 on, use valuefragments.run_grouped",
        DeprecationWarning,
        stacklevel=2,
    )
    async with asyncio_TaskGroup() as the_task_group:
        return [
            the_task_group.create_task(to_inner_task(funcall, the_executor))
            for funcall in the_functioncalls
        ]


async def run_grouped_in_tpe(
    the_functioncalls: list[Callable[[], _FunCallResultT]],
) -> list[_FunCallResultT]:
    """Run functions grouped (asyncio_TaskGroup) in ThreadPoolExecutor.

    As for now the functions need to be without parameters,
    prepare your calls with functools.partial.
    """
    warn(
        "Will be removed from v0.4 on, use valuefragments.run_grouped",
        DeprecationWarning,
        stacklevel=2,
    )
    with ThreadPoolExecutor() as pool_executor:
        return [
            ready_task.result()
            for ready_task in await run_calls_in_executor(
                the_functioncalls, pool_executor
            )
        ]


async def run_grouped_in_ppe(
    the_functioncalls: list[Callable[[], _FunCallResultT]],
) -> list[_FunCallResultT]:
    """Run functions grouped (asyncio_TaskGroup) in ProcessPoolExecutor.

    As for now the functions need to be without parameters,
    prepare your calls with functools.partial.
    """
    warn(
        "Will be removed from v0.4 on, use valuefragments.run_grouped",
        DeprecationWarning,
        stacklevel=2,
    )
    with ProcessPoolExecutor() as pool_executor:
        return [
            ready_task.result()
            for ready_task in await run_calls_in_executor(
                the_functioncalls, pool_executor
            )
        ]


@moduleexport
def getselectedhreflinks(
    thebaseurl: str = "https://www.goc-stuttgart.de/event-guide/ergebnisarchiv",
    thesubstring: str = "fileadmin/ergebnisse/2024",
    thetimeout: int | tuple[int, int] = (5, 10),
) -> list[str]:
    """Parse HTML from URL for anchor-tag href matches by XPATH."""
    # <https://devhints.io/xpath> <https://stackoverflow.com/q/78877951>
    try:
        thesourcehtml: requests_Response = requests_get(
            url=thebaseurl, timeout=thetimeout
        )
    except requests_exceptions.Timeout:
        thelogger.error("timeout exception while fetching %s", thebaseurl)
        return []
    except requests_exceptions.RequestException:
        thelogger.exception("request failed while fetching %s", thebaseurl)
        return []
    # Connect Timeout 5s, 10s for transmission
    thelogger.debug(
        "Request to %s with Status %i and Reason %s",
        thebaseurl,
        thesourcehtml.status_code,
        thesourcehtml.reason,
    )
    from lxml.html import fromstring  # pylint: disable=import-outside-toplevel

    result = fromstring(html=thesourcehtml.content).xpath(
        f'//a/@href[contains(string(), "{thesubstring}")]'
    )
    return list(result)


def print_time_result(wall: float, user: float, system: float) -> None:
    """Print Time Result."""
    load_percent = 0.0 if wall == 0 else 100 * (user + system) / wall
    print(
        f"{wall:8.3f} [s]",
        f"(User: {user:8.3f} [s]",
        f"System: {system:8.3f} [s])",
        f"{load_percent:6.2f}% Load" if wall != 0 else "N/A Load",
        sep="\t",
    )


@moduleexport
def setuplogger(LOGGERNAME: str) -> logging_Logger:
    """Setup Logging environment."""
    thelogger: logging_Logger = logging_getLogger(LOGGERNAME)
    # https://docs.python.org/3/library/logging#logrecord-attributes
    if not thelogger.hasHandlers():
        logformatter: logging_Formatter = logging_Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        logfilehandler: logging_FileHandler = logging_FileHandler(
            f"{LOGGERNAME}.log", encoding="utf-8"
        )
        logfilehandler.setFormatter(logformatter)
        thelogger.addHandler(logfilehandler)
        thelogger.propagate = False
        if __debug__:
            thelogger.setLevel(logging_DEBUG)
        else:
            thelogger.setLevel(logging_INFO)
        thelogger.info(
            "Logging handler configured in process %i / thread %i",
            os_getpid(),
            threading.get_native_id(),
        )
        thelogger.debug("%s", traceback.format_stack())
    return thelogger
