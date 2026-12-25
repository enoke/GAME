"""peak.py SCRIPT ARGS...: runs a script and says how much memory it took at most."""
import sys, runpy, ctypes, time
from ctypes import wintypes
class C(ctypes.Structure): _fields_=[("cb",wintypes.DWORD),("f",wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in "peak now a b c d e g".split()]
t=time.time(); sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name="__main__"); c=C(); c.cb=ctypes.sizeof(c)
ctypes.windll.kernel32.GetCurrentProcess.restype=wintypes.HANDLE; ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(C),wintypes.DWORD]
ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(c),c.cb); print("at most",round(c.peak/1e6),"MB,",round(time.time()-t),"s")
