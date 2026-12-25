"""promised.py: prints how many MB Windows can still promise to programs (the limit of memory and page file, less what is taken)."""
import ctypes


class Memory(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
        (name, ctypes.c_uint64) for name in ("total", "free", "limit", "left", "virtual", "virtual_free", "extended")]


memory = Memory(size=ctypes.sizeof(Memory))
ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
print(memory.left >> 20)
