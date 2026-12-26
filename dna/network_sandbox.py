"""Allow filesystem sockets after the gateway binds its loopback listener."""

import ctypes
import errno
import socket

ALLOW = 0x7FFF0000
DENY = 0x00050000 | errno.EPERM
NOT_EQUAL = 1


class Argument(ctypes.Structure):
    _fields_ = [("index", ctypes.c_uint), ("operator", ctypes.c_int),
                ("value", ctypes.c_uint64), ("mask", ctypes.c_uint64)]


def restrict_new_sockets():
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int,
                                          ctypes.c_uint, ctypes.POINTER(Argument)]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.restype = None

    rules = lib.seccomp_init(ALLOW)
    if not rules:
        raise RuntimeError("Could not initialize the gateway socket restriction.")
    try:
        # The listener is already bound. Accepting requests on it does not create
        # a socket via this syscall, and the worker connection uses AF_UNIX.
        syscall = lib.seccomp_syscall_resolve_name(b"socket")
        argument = Argument(0, NOT_EQUAL, socket.AF_UNIX, 0)
        if syscall < 0 or lib.seccomp_rule_add_array(rules, DENY, syscall, 1, ctypes.byref(argument)):
            raise RuntimeError("Could not set the gateway socket restriction.")
        if lib.seccomp_load(rules):
            raise RuntimeError("Could not activate the gateway socket restriction.")
    finally:
        lib.seccomp_release(rules)
