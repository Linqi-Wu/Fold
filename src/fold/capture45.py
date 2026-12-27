"""One window only. No input APIs, screen rectangle grabs or disk buffers."""
import ctypes as c
import atexit
import threading
import time
import uuid
from contextlib import ExitStack
from PIL import Image

P, I, U, ref = c.c_void_p, c.c_int32, c.c_uint32, c.byref
_init_lock = threading.Lock()
_mta = P()


def _keep_mta(rt):
    # FramePool work can finish asynchronously after a short-lived sampler exits.
    with _init_lock:
        if not _mta:
            _ok(rt.CoIncrementMTAUsage(ref(_mta)))
            atexit.register(rt.CoDecrementMTAUsage, _mta)


class Size(c.Structure):
    _fields_ = [('w', I), ('h', I)]


class Mapped(c.Structure):
    _fields_ = [('pixels', P), ('pitch', U), ('depth', U)]


def _iid(value):
    return c.create_string_buffer(uuid.UUID(value).bytes_le)


def _method(p, index, result, types, *args):
    fn = c.cast(p, c.POINTER(c.POINTER(P))).contents[index]
    return c.WINFUNCTYPE(result, P, *types)(fn)(p, *args)


def _ok(hr):
    if hr < 0:
        raise OSError('WGC 0x%08X' % (hr & 0xffffffff))


def _call(p, index, types, *args):
    _ok(_method(p, index, I, types, *args))


def _release(p):
    _method(p, 2, U, ())


def _close(p):
    close = P()
    try:
        _call(p, 0, (P, P), _iid('30d5a829-7fa4-4026-83bb-d75bae4ea99e'), ref(close))
        _call(close, 6, ())
    except OSError:
        pass
    finally:
        if close:
            _release(close)


def capture(hwnd, cancel, timeout=2.5):
    """Use a free-threaded WGC pool on the worker, releasing GPU resources per sample."""
    rt, d3d = c.WinDLL('combase'), c.WinDLL('d3d11')
    with ExitStack() as stack:
        def own(p, closable=False):
            if not p:
                raise OSError('missing capture object')
            stack.callback(_release, p)
            if closable:
                stack.callback(_close, p)
            return p

        def get(p, index, *args, closable=False):
            out = P()
            _call(p, index, (P,) * (len(args)+1), *args, ref(out))
            return own(out, closable)

        def factory(suffix, iid):
            name = 'Windows.Graphics.Capture.' + suffix
            h, obj = P(), P()
            _ok(rt.WindowsCreateString(c.c_wchar_p(name), len(name), ref(h)))
            try:
                _ok(rt.RoGetActivationFactory(h, _iid(iid), ref(obj)))
                return own(obj)
            finally:
                rt.WindowsDeleteString(h)

        if cancel.is_set():
            raise InterruptedError()
        _keep_mta(rt)
        hr = rt.RoInitialize(1)
        if hr >= 0:
            stack.callback(rt.RoUninitialize)
        elif hr != -2147417850:
            _ok(hr)
        interop = factory('GraphicsCaptureItem', '3628e81b-3cac-4c60-b7f4-23ce0e0c3356')
        item = get(interop, 3, P(hwnd), _iid('79c3f95b-31f7-4ec2-a464-632ef5d30760'))
        size = Size()
        _call(item, 7, (P,), ref(size))
        w, h = size.w, size.h
        if min(w, h) < 64 or w * h > 35_000_000:
            raise OSError('invalid capture dimensions')
        device, context, bridge = P(), P(), P()
        _ok(d3d.D3D11CreateDevice(None, 1, None, 32, None, 0, 7, ref(device), None, ref(context)))
        own(device)
        own(context)
        dxgi = get(device, 0, _iid('54ec77fa-1377-44e6-8c32-88fd5f44c84c'))
        _ok(d3d.CreateDirect3D11DeviceFromDXGIDevice(dxgi, ref(bridge)))
        own(bridge)
        pools = factory('Direct3D11CaptureFramePool', '589b103f-6bbc-5df5-a991-02e28b3b66d5')
        pool = P()
        _call(pools, 6, (P, I, I, Size, P), bridge, 87, 2, size, ref(pool))
        own(pool, True)
        session = get(pool, 10, item, closable=True)
        _call(session, 6, ())
        deadline = time.monotonic() + timeout
        frame = P()
        while not frame:
            if cancel.wait(.02):
                raise InterruptedError()
            if time.monotonic() > deadline:
                raise TimeoutError('no window frame')
            _call(pool, 7, (P,), ref(frame))
        own(frame, True)
        actual = Size()
        _call(frame, 8, (P,), ref(actual))
        if (actual.w, actual.h) != (w, h):
            raise OSError('resized during capture')
        surface = get(frame, 6)
        access = get(surface, 0, _iid('a9b3d012-3df2-4ee3-b8d1-8695f457d3c1'))
        tex = get(access, 3, _iid('6f15aaf2-d208-4e89-9ab4-489535d34f9c'))
        desc = (U * 11)()
        _method(tex, 10, None, (P,), ref(desc))
        if desc[:6] != [w, h, 1, 1, 87, 1]:
            raise OSError('unsupported texture')
        desc[7:] = [3, 0, 0x20000, 0]
        staging = get(device, 5, ref(desc), None)
        _method(context, 47, None, (P, P), staging, tex)
        mapped = Mapped()
        _call(context, 14, (P, U, U, U, P), staging, 0, 1, 0, ref(mapped))
        try:
            if not mapped.pixels or not w*4 <= mapped.pitch <= w*4 + 16384:
                raise OSError('unexpected frame stride')
            buf = c.string_at(mapped.pixels, mapped.pitch*h)
            return Image.frombytes('RGB', (w, h), buf, 'raw', 'BGRX', mapped.pitch, 1)
        finally:
            _method(context, 15, None, (P, U), staging, 0)
