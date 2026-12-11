"""GPU scheduling priority for processes (Windows WDDM).

Windows schedules every GPU user (games, CUDA, NVENC) through its GPU scheduler. A process
with the IDLE / BELOW_NORMAL scheduling class only gets the GPU when games and the desktop
do not need it, so Roblox & Co. keep running smoothly while clips are being made. This is
not a hard percentage cap: when nothing else wants the GPU, the job still uses all of it.
"""
import ctypes
import sys

IDLE, BELOW_NORMAL, NORMAL = 0, 1, 2
_PROCESS_SET_INFORMATION = 0x0200
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def set_gpu_priority(pid, level):
    """True if Windows accepted the new GPU scheduling class for pid."""
    if sys.platform != "win32":
        return False
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        gdi = ctypes.WinDLL("gdi32")
        fn = gdi.D3DKMTSetProcessSchedulingPriorityClass
        fn.argtypes = [ctypes.c_void_p, ctypes.c_int]
        fn.restype = ctypes.c_long
        k32.OpenProcess.restype = ctypes.c_void_p
        h = k32.OpenProcess(_PROCESS_SET_INFORMATION | _PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not h:
            return False
        try:
            return fn(h, int(level)) == 0
        finally:
            k32.CloseHandle(ctypes.c_void_p(h))
    except Exception:
        return False


def apply_tree(pid, level):
    """Apply to a process and all its children; returns how many were set."""
    import psutil
    n = 0
    try:
        root = psutil.Process(pid)
        for p in [root] + root.children(recursive=True):
            n += bool(set_gpu_priority(p.pid, level))
    except Exception:
        pass
    return n


if __name__ == "__main__":  # python gpu_priority.py <pid> [level]
    print(apply_tree(int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else IDLE))
