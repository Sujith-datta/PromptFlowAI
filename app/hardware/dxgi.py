"""Read-only IDXGIFactory1 / IDXGIAdapter1 query on Windows."""

import ctypes as c
import uuid


def graphics():
    ptr = c.c_void_p

    class Description(c.Structure):
        _fields_ = [
            ("name", c.c_wchar * 128),
            ("ids", c.c_uint * 4),
            ("dedicated", c.c_size_t),
            ("system", c.c_size_t),
            ("shared", c.c_size_t),
            ("luid", c.c_uint * 2),
            ("flags", c.c_uint),
        ]

    def method(obj, slot, *args):
        table = c.cast(obj, c.POINTER(c.POINTER(ptr))).contents
        return c.WINFUNCTYPE(c.c_long, ptr, *args)(table[slot])

    factory = ptr()
    iid = uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le
    if c.windll.dxgi.CreateDXGIFactory1(iid, c.byref(factory)) != 0:
        return {}
    names = []
    memory = []
    try:
        for i in range(16):
            adapter = ptr()
            if (
                method(factory, 12, c.c_uint, c.POINTER(ptr))(
                    factory, i, c.byref(adapter)
                )
                != 0
            ):
                break
            try:
                desc = Description()
                if (
                    method(adapter, 10, c.POINTER(Description))(adapter, c.byref(desc))
                    == 0
                    and not desc.flags & 2
                ):
                    names.append(desc.name)
                    memory.append(
                        f"{desc.dedicated / 2**20:.0f} MiB dedicated, {desc.shared / 2**20:.0f} MiB shared"
                    )
            finally:
                method(adapter, 2)(adapter)
    finally:
        method(factory, 2)(factory)
    return (
        {"GPU": ", ".join(names), "Graphics memory": " / ".join(memory)}
        if names
        else {}
    )
