"""Windows SpaceMouse pilot for Clarisse 5.0 SP13, in Python 3."""
import ctypes as C
from ctypes import wintypes as W
import json
import math
import os
import re
import struct
import time
import uuid

# Signed indices into raw X/Y/Z and Rx/Ry/Rz; output is camera-local XYZ.
AXES = (1, -3, 2, 4, -6, 5)
SPEED = 2.0
TURN = 1.2
ZERO = (0, 0, 0)
DEFAULT_MULTIPLIERS = (1.0, 1.0)
SPEED_SLIDER_RANGE = (0.10, 4.0)
MIN_SPEED = SPEED_SLIDER_RANGE[0]
SPEED_ATTRIBUTES = ("spacemouse_move_speed", "spacemouse_turn_speed")
SETTINGS_PATH = os.path.join(os.path.dirname(__file__), "speed-settings.json")
_session = None
_project_events = None


def read_multipliers():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as stream:
            saved = json.load(stream)
        if not isinstance(saved, dict):
            return DEFAULT_MULTIPLIERS
    except (OSError, ValueError):
        return DEFAULT_MULTIPLIERS

    def read_value(key):
        value = saved.get(key)
        if type(value) in (float, int) and value >= MIN_SPEED and math.isfinite(value):
            return float(value)
        return 1.0

    return read_value("move"), read_value("turn")


def decode(data, split_rotation=False):
    if len(data) >= 13 and data[0] == 1 and not split_rotation:
        v = struct.unpack_from("<6h", data, 1)
        return [(0, v[:3]), (1, v[3:])]
    if len(data) >= 7 and data[0] in (1, 2):
        return [(data[0]-1, struct.unpack_from("<3h", data, 1))]
    return []

def response(v):
    m = min(1, abs(v)/350)
    return math.copysign((max(0, m-0.055)/0.945)**1.35, v)

def multiply(a, b):
    w,x,y,z = a
    v,i,j,k = b
    return (w*v-x*i-y*j-z*k, w*i+x*v+y*k-z*j,
            w*j-x*k+y*v+z*i, w*k+x*j-y*i+z*v)

def matrix(q):
    w,x,y,z=q
    return ((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)),
            (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)),
            (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)))

class Pose:
    def __init__(self):
        self.xyz=(0.,1.65,5.)
        self.q=(1.,0.,0.,0.)

    def advance(self, raw, dt, multipliers=DEFAULT_MULTIPLIERS):
        axes=[response(raw[abs(i)-1]*(1 if i>0 else -1)) for i in AXES]
        if not any(axes) or not 0 < dt <= 0.05:
            return False
        move, turn = multipliers
        stride = (SPEED * dt) * move
        displacement = [sum(a * b for a, b in zip(row, axes[:3])) * stride for row in matrix(self.q)]
        next_xyz = tuple(x + d for x, d in zip(self.xyz, displacement))
        if all(math.isfinite(x) for x in next_xyz):
            self.xyz = next_xyz
        omega=axes[3:]
        n=math.sqrt(sum(v*v for v in omega))
        if n:
            half = (n * TURN * dt / 2) * turn
            q=multiply(self.q,(math.cos(half),*(v*math.sin(half)/n for v in omega)))
            norm=math.sqrt(sum(v*v for v in q))
            self.q=tuple(v/norm for v in q)
        return True

class Device(C.Structure):
    _fields_=[("page",W.USHORT),("usage",W.USHORT),("flags",W.DWORD),("window",W.HWND)]

class Header(C.Structure):
    _fields_=[("kind",W.DWORD),("size",W.DWORD),("device",W.HANDLE),("wp",W.WPARAM)]

Callback=getattr(C,"WINFUNCTYPE",C.CFUNCTYPE)(C.c_ssize_t,W.HWND,W.UINT,W.WPARAM,W.LPARAM)

class WindowClass(C.Structure):
    _fields_=[("style",W.UINT),("callback",Callback),("extra1",C.c_int),("extra2",C.c_int),
              ("instance",W.HINSTANCE),("icon",W.HICON),("cursor",W.HANDLE),("background",W.HBRUSH),
              ("menu",W.LPCWSTR),("name",W.LPCWSTR)]

def bind(dll,name,result,*args):
    fn=getattr(dll,name)
    fn.restype,fn.argtypes=result,args
    return fn

class RawMouse:
    def __init__(self):
        u=C.WinDLL("user32",use_last_error=True)
        self.foreground=bind(u,"GetForegroundWindow",W.HWND)
        self.window_pid=bind(u,"GetWindowThreadProcessId",W.DWORD,W.HWND,C.POINTER(W.DWORD))
        self.default=bind(u,"DefWindowProcW",C.c_ssize_t,W.HWND,W.UINT,W.WPARAM,W.LPARAM)
        self.data=bind(u,"GetRawInputData",W.UINT,W.HANDLE,W.UINT,W.LPVOID,C.POINTER(W.UINT),W.UINT)
        self.info=bind(u,"GetRawInputDeviceInfoW",W.UINT,W.HANDLE,W.UINT,W.LPVOID,C.POINTER(W.UINT))
        self.get_devices=bind(u,"GetRegisteredRawInputDevices",W.UINT,C.POINTER(Device),C.POINTER(W.UINT),W.UINT)
        self.register=bind(u,"RegisterRawInputDevices",W.BOOL,C.POINTER(Device),W.UINT,W.UINT)
        self.class_on=bind(u,"RegisterClassW",W.WORD,C.POINTER(WindowClass))
        self.class_off=bind(u,"UnregisterClassW",W.BOOL,W.LPCWSTR,W.HINSTANCE)
        self.create=bind(u,"CreateWindowExW",W.HWND,W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,
                         C.c_int,C.c_int,C.c_int,C.c_int,W.HWND,W.HANDLE,W.HINSTANCE,W.LPVOID)
        self.destroy=bind(u,"DestroyWindow",W.BOOL,W.HWND)
        self.instance=bind(C.WinDLL("kernel32"),"GetModuleHandleW",W.HINSTANCE,W.LPCWSTR)(None)
        self.name="ClarisseSpaceMouseFly_"+uuid.uuid4().hex
        self.callback=Callback(self.dispatch)
        self.window=None
        self.atom=0
        self.device=None
        self.split_rotation=False
        self.owned=False
        self.allowed={}
        self.stamps=[0.,0.]
        self.values=[ZERO,ZERO]
        self.reports=0
        self.error=None

    def focused(self):
        pid=W.DWORD()
        window=self.foreground()
        return bool(window and self.window_pid(window,C.byref(pid)) and pid.value==os.getpid())

    def registrations(self):
        n=W.UINT()
        if self.get_devices(None,C.byref(n),C.sizeof(Device))==0xffffffff:
            raise C.WinError(C.get_last_error())
        if not n.value:
            return []
        buf=(Device*n.value)()
        if self.get_devices(buf,C.byref(n),C.sizeof(Device))==0xffffffff:
            raise C.WinError(C.get_last_error())
        return list(buf)[:n.value]

    def open(self):
        if any((d.page,d.usage)==(1,8) for d in self.registrations()):
            raise RuntimeError("Clarisse already has a multi-axis Raw Input registration.")
        self.atom=self.class_on(C.byref(WindowClass(callback=self.callback,instance=self.instance,name=self.name)))
        if not self.atom:
            raise C.WinError(C.get_last_error())
        try:
            self.window=self.create(0,self.name,None,0,0,0,0,0,W.HWND(-3),None,self.instance,None)
            if not self.window or not self.register(C.byref(Device(1,8,0x2100,self.window)),1,C.sizeof(Device)):
                raise C.WinError(C.get_last_error())
            self.owned=True
        except Exception:
            self.close()
            raise

    def close(self):
        if self.window:
            if self.owned and any((d.page,d.usage,d.window)==(1,8,self.window) for d in self.registrations()):
                self.register(C.byref(Device(1,8,1,None)),1,C.sizeof(Device))
            self.destroy(self.window)
            self.window=None
        self.owned=False
        if self.atom:
            self.class_off(self.name,self.instance)
            self.atom=0

    def hid(self, lp):
        n=W.UINT()
        hs=C.sizeof(Header)
        if self.data(lp,0x10000003,None,C.byref(n),hs)!=0 or not hs+8<=n.value<=16384:
            return
        buf=C.create_string_buffer(n.value)
        if self.data(lp,0x10000003,buf,C.byref(n),hs)!=n.value:
            return
        h=Header.from_buffer(buf)
        if h.kind!=2 or not h.device:
            return
        if h.device not in self.allowed:
            chars=W.UINT()
            self.info(h.device,0x20000007,None,C.byref(chars))
            if not 0<chars.value<2048:
                return
            name=C.create_unicode_buffer(chars.value+1)
            self.info(h.device,0x20000007,name,C.byref(chars))
            name=name.value.upper()
            self.allowed[h.device]="VID_256F" in name or ("VID_046D" in name and "PID_C62" in name)
        if not self.allowed[h.device] or self.device not in (None,h.device):
            return
        raw=buf.raw
        size,count=struct.unpack_from("<II",raw,hs)
        start=hs+8
        if not size or start+size*count>len(raw):
            return
        for offset in range(start,start+size*count,size):
            report=raw[offset:offset+size]
            if len(report)>=7 and report[0]==2:
                self.split_rotation=True
            values=decode(report,self.split_rotation)
            if values:
                self.device=h.device
                self.reports+=1
                for axis,v in values:
                    self.values[axis]=v
                    self.stamps[axis]=time.monotonic()

    def dispatch(self, window,msg,wp,lp):
        try:
            if msg==0xff and self.focused():
                self.hid(lp)
            elif msg==0xfe and wp==2:
                self.allowed.pop(lp,None)
                if self.device==lp:
                    self.device=None
                    self.split_rotation=False
                    self.stamps[:]=[0.,0.]
        except Exception as error:
            self.error=str(error)
        return self.default(window,msg,wp,lp)

    def sample(self, now):
        if not self.focused():
            self.stamps[:]=[0.,0.]
        return tuple(a for v,t in zip(self.values,self.stamps) for a in (v if now-t<0.18 else ZERO))

def is_fly_camera(camera):
    return bool(
        camera is not None
        and camera.is_valid()
        and camera.is_kindof("CameraPerspective")
        and (
            re.fullmatch(r"SpaceMouse[_ ]Fly(?:[_ .]?\d+)?", str(camera.get_name()), re.IGNORECASE)
            or bool(camera.attribute_exists(SPEED_ATTRIBUTES[0]))
        )
    )


def selected_camera(ix):
    cameras = ix.selection.get_objects()
    selected = [camera for camera in cameras if is_fly_camera(camera)]
    if len(selected) > 1:
        raise RuntimeError("Select just one SpaceMouse camera.")
    return selected[0] if selected else None


def find_camera(ix):
    cameras = ix.api.OfObjectArray()
    ix.application.get_factory().get_root().get_all_objects("CameraPerspective", cameras)
    matches = [camera for camera in cameras if is_fly_camera(camera)]
    if len(matches) > 1:
        raise RuntimeError("There are multiple SpaceMouse cameras. Select the one to use.")
    return matches[0] if matches else None


def configure_speeds(ix, camera):
    defaults = read_multipliers()
    for name, value in zip(SPEED_ATTRIBUTES, defaults):
        attr = camera.attribute_exists(name)
        if attr:
            if attr.is_range_enabled():
                attr.enable_range(False)
            continue
        attr = ix.add_attribute(camera, name, "double", "SpaceMouse Fly")
        if attr is None:
            raise RuntimeError("Could not add SpaceMouse speed to the selected camera.")
        attr.set_saveable(True)
        attr.set_numeric_ui_range(*SPEED_SLIDER_RANGE)
        attr.enable_ui_range(True)
        attr.set_slider(True)
        attr.set_double(value)


def camera_rates(camera):
    rates = [camera.get_attribute(name).get_double() for name in SPEED_ATTRIBUTES]
    return tuple(
        max(MIN_SPEED, value) if math.isfinite(value) else 1.0
        for value in rates
    )


class Session:
    def __init__(self, ix):
        self.ix = ix
        self.camera_path = None
        self.pose = Pose()
        self.mouse = RawMouse()
        self.active = False
        self.last = time.monotonic()
        self.moves = 0

    def say(self, message):
        self.ix.log_info("[SpaceMouse Fly] " + message)

    def start(self, camera):
        self.mouse.open()
        try:
            if camera is None:
                camera = self.ix.create_object("SpaceMouse_Fly", "CameraPerspective")
                if camera is None or not camera.is_valid():
                    raise RuntimeError("Cannot create the navigation camera.")
                initial = self.ix.api.GMathVec3d(*self.pose.xyz)
                camera.get_attribute("translate").set_vec3d(initial)
            if not camera.is_editable():
                raise RuntimeError("The SpaceMouse camera is read-only.")
            configure_speeds(self.ix, camera)
            self.camera_path = str(camera.get_full_name())
            self.read_pose(camera)
            self.ix.selection.select(camera)
            self.last = time.monotonic()
            self.active = True
            self.ix.application.add_to_event_loop_single(self.tick)
        except Exception:
            self.stop()
            raise
        self.say("ON. In the 3D View press L to look through " + self.camera_path + ".")

    def read_pose(self, camera):
        translation = camera.get_attribute("translate")
        rotation = camera.get_attribute("rotate")
        order = camera.get_attribute("rotation_order").get_long()
        api = self.ix.api
        mat = api.GMathMatrix3x3d()
        mat.set_rotation(api.GMathVec3d(*(rotation.get_double(i) for i in range(3))), order)
        quat = api.GMathQuat()
        quat.set_rotation(mat)
        self.pose.xyz = tuple(translation.get_double(i) for i in range(3))
        self.pose.q = tuple(quat[i] for i in range(4))

    def apply(self, camera, previous_xyz, previous_q):
        api = self.ix.api
        if self.pose.xyz != previous_xyz:
            camera.get_attribute("translate").set_vec3d(api.GMathVec3d(*self.pose.xyz))
        if self.pose.q != previous_q:
            order = camera.get_attribute("rotation_order").get_long()
            quat = api.GMathQuat.create(self.pose.q[0], api.GMathVec3d(*self.pose.q[1:]))
            mat = api.GMathMatrix3x3d()
            quat.get_rotation(mat)
            angles = api.GMathVec3d()
            api.GMathMatrix3x3d.compute_euler_angles(mat, angles, order)
            camera.get_attribute("rotate").set_vec3d(angles)

    def tick(self):
        if not self.active:
            return
        try:
            if self.mouse.error:
                raise RuntimeError(self.mouse.error)
            now = time.monotonic()
            dt = now - self.last
            if dt >= 1 / 40:
                self.last = now
                camera = self.ix.item_exists(self.camera_path)
                if not is_fly_camera(camera):
                    self.stop()
                    return
                raw = self.mouse.sample(now)
                if dt < 0.25 and any(raw):
                    previous_xyz, previous_q = self.pose.xyz, self.pose.q
                    if self.pose.advance(raw, min(dt, 0.05), camera_rates(camera)):
                        self.apply(camera, previous_xyz, previous_q)
                        self.moves += 1
                        if self.moves == 1:
                            self.say("Received input and moved the camera.")
            self.ix.application.add_to_event_loop_single(self.tick)
        except Exception as error:
            self.stop()
            self.ix.log_error("[SpaceMouse Fly] " + str(error))

    def stop(self):
        self.active = False
        self.mouse.close()
        self.say("OFF. {} HID reports, {} camera updates.".format(self.mouse.reports, self.moves))


def watch_project_load(ix):
    global _project_events
    if _project_events is None:
        class ProjectEvents(ix.api.EventObject):
            def __init__(self):
                super().__init__()
                self.connect(ix.application, "EVT_ID_APPLICATION_PROJECT_LOAD_START", self.stop_fly)

            def stop_fly(self, sender, event):
                if _session is not None and _session.active:
                    _session.stop()

        _project_events = ProjectEvents()


def toggle(ix):
    global _session
    try:
        camera = selected_camera(ix)
        if _session is not None and _session.active:
            _session.stop()
            if camera is None or str(camera.get_full_name()) == _session.camera_path:
                return
        if camera is None:
            camera = find_camera(ix)
        watch_project_load(ix)
        _session = Session(ix)
        _session.start(camera)
    except RuntimeError as error:
        ix.log_warning("[SpaceMouse Fly] " + str(error))
