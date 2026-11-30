import ctypes as c

core = c.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
services = c.CDLL('/System/Library/Frameworks/CoreServices.framework/CoreServices')
core.CFStringCreateWithCString.argtypes = [c.c_void_p, c.c_char_p, c.c_uint32]
core.CFStringCreateWithCString.restype = c.c_void_p
services.LSCopyDefaultHandlerForURLScheme.argtypes = [c.c_void_p]
services.LSCopyDefaultHandlerForURLScheme.restype = c.c_void_p
core.CFStringGetCString.argtypes = [c.c_void_p, c.c_char_p, c.c_long, c.c_uint32]
utf8 = 0x08000100
scheme = core.CFStringCreateWithCString(None, b'gather2', utf8)
handler = services.LSCopyDefaultHandlerForURLScheme(scheme)
if handler:
    buffer = c.create_string_buffer(4096)
    if not core.CFStringGetCString(handler, buffer, len(buffer), utf8):
        raise ValueError('gather2 기본 핸들러를 읽을 수 없습니다')
    print(buffer.value.decode())
