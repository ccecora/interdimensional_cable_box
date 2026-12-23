"""Runs on the Pi: plays a folder and logs what happens, to find why the Pi restarts
(HANDOFF Blocker 3).

Usage: sudo python3 playback_logger.py FOLDER SECONDS new|old LOGDIR [--brightness PERCENT]
  new = ~/bin/tv.sh as it is
  old = decoded frames copied through mpv (--hwdec=v4l2m2m-copy)

Writes to LOGDIR: health.log (one line a second), mpv.log, kernel.log, firmware.log and
firmware-assert.log. Create LOGDIR/stop to end early.

As root it also puts a short heartbeat in the kernel log every second. The ramoops crash recorder
keeps that through a watchdog reset, so the last heartbeat shows what was still working. Without
root it runs without the heartbeat and the firmware logs.
"""
import argparse
import array
import fcntl
import json
import os
import pwd
import re
import signal
import socket
import struct
import subprocess
import sys
import threading
import time

PRINTK = "/proc/sys/kernel/printk"  # which kernel messages reach the crash recorder
SHOW_ALL_MESSAGES = "8"
LOW_VOLTAGE_ALARM = "/sys/class/hwmon/hwmon1/in0_lcrit_alarm"
HEARTBEAT_MAX = 170  # characters

# Name in /proc/interrupts -> label in the log
INTERRUPTS = {"vc4 crtc": "vbl", "VCHIQ doorbell": "vchiq", "mmc0": "sd", "mmc1": "wifi"}

# Firmware request: label -> (tag, argument, position of the answer in the reply)
FIRMWARE_REQUESTS = {
    "throttled": (0x30046, 0, 5),
    "temperature": (0x30006, 0, 6),
    "microvolts": (0x30003, 1, 6),
    "arm_hz": (0x30047, 3, 6),
}
FIRMWARE_IOCTL = 0xC0046400

GPU = "/dev/dri/card0"
SCREEN_CRTC = 95  # the display output on this Pi
SET_GAMMA_IOCTL = 0xC02064A5
GAMMA_STEPS = 256

DROP_COUNTERS = ("frame-drop-count", "decoder-frame-drop-count", "vo-delayed-frame-count")
MPV_PROPERTIES = ("time-pos", "avsync", "hwdec-current", *DROP_COUNTERS)


# --- Small helpers ---------------------------------------------------------------------------

def read(path):
    """The file's text, or an empty string if it can't be read."""
    try:
        with open(path) as file:
            return file.read()
    except OSError:
        return ""


def write(path, text):
    with open(path, "w") as file:
        file.write(text)


def rounded(number, digits):
    return None if number is None else round(number, digits)


def set_brightness(percent):
    """Dim the picture in the display hardware, which leaves decoding and playback alone.

    Only works while no other program controls the screen, so not while mpv is running.
    """
    levels = array.array("H", [int(step * 257 * percent / 100) for step in range(GAMMA_STEPS)])
    address = levels.buffer_info()[0]
    request = struct.pack("IIQQQ", SCREEN_CRTC, GAMMA_STEPS, address, address, address)
    with open(GPU, "rb", buffering=0) as screen:
        fcntl.ioctl(screen, SET_GAMMA_IOCTL, request)


# --- Readings from /proc ---------------------------------------------------------------------

def stat_fields(path):
    """The fields after the process name in a /proc stat file (the name can contain spaces)."""
    return read(path).rpartition(")")[2].split()


def cpu_seconds(pid):
    fields = stat_fields(f"/proc/{pid}/stat")
    if not fields:
        return 0
    user, system = int(fields[11]), int(fields[12])
    return (user + system) / os.sysconf("SC_CLK_TCK")


def interrupt_counts():
    counts = dict.fromkeys(INTERRUPTS.values(), 0)
    for line in read("/proc/interrupts").splitlines():
        for name, label in INTERRUPTS.items():
            if line.endswith(name):
                counts[label] += int(line.split()[1])
    return counts


def stuck_threads(pid):
    """The process's threads that are waiting inside the kernel, and where."""
    folder = f"/proc/{pid}/task"
    stuck = []
    try:
        threads = os.listdir(folder)
    except OSError:  # the process has ended
        threads = []
    for thread in threads:
        fields = stat_fields(f"{folder}/{thread}/stat")
        if fields and fields[0] == "D":
            name = read(f"{folder}/{thread}/comm").strip()
            stuck.append(f"{name}:{read(f'{folder}/{thread}/wchan') or '?'}")
    return ",".join(stuck) or "-"


def memory():
    found = re.findall(r"(MemAvailable|CmaFree|SwapFree|Dirty):\s+(\d+)", read("/proc/meminfo"))
    return " ".join(f"{name}={int(kb) // 1024}MB" for name, kb in found)


# --- Checks that could hang, each run in its own thread --------------------------------------

class Probe(threading.Thread):
    """Repeats a check in the background, so one that hangs can't stop the heartbeat."""

    def __init__(self, check, every):
        super().__init__(daemon=True)
        self.check = check
        self.every = every
        self.value = {}
        self.error = ""
        self.last_duration = 0
        self.started_at = None  # set only while a check is running

    def run(self):
        while True:
            self.run_once()
            time.sleep(self.every)

    def run_once(self):
        started = self.started_at = time.monotonic()
        try:
            self.value, self.error = self.check() or {}, ""
        except Exception as error:
            self.value, self.error = {}, type(error).__name__
        self.last_duration = time.monotonic() - started
        self.started_at = None

    def milliseconds(self):
        """How long the last check took, or how long the current one has been stuck if longer."""
        started = self.started_at
        running = time.monotonic() - started if started else 0
        return int(1000 * max(self.last_duration, running))


def ask_firmware():
    """Ask the graphics firmware directly, as vcgencmd does. A slow answer means trouble."""
    answers = {}
    with open("/dev/vcio", "rb", buffering=0) as device:
        for label, (tag, argument, position) in FIRMWARE_REQUESTS.items():
            message = array.array("I", [32, 0, tag, 8, 0, argument, 0, 0])
            fcntl.ioctl(device, FIRMWARE_IOCTL, message, True)
            answers[label] = message[position]
    return answers


class MpvClient:
    """Reads mpv's state over its control socket, reconnecting after any failure."""

    def __init__(self, path):
        self.path = path
        self.connection = None
        self.replies = None

    def state(self):
        try:
            if self.connection is None:
                self.connect()
            self.send_requests()
            return self.read_replies()
        except Exception:
            self.connection = None
            raise

    def connect(self):
        connection = socket.socket(socket.AF_UNIX)
        connection.settimeout(5)
        connection.connect(self.path)
        self.connection, self.replies = connection, connection.makefile("r")

    def send_requests(self):
        requests = [json.dumps({"command": ["get_property", name], "request_id": number})
                    for number, name in enumerate(MPV_PROPERTIES, start=1)]
        self.connection.sendall(("\n".join(requests) + "\n").encode())

    def read_replies(self):
        state = {}
        while len(state) < len(MPV_PROPERTIES):
            line = self.replies.readline()
            if not line:
                raise ConnectionError
            reply = json.loads(line)
            if reply.get("request_id"):  # anything else is an event, not an answer
                state[MPV_PROPERTIES[reply["request_id"] - 1]] = reply.get("data")
        return state


# --- The logger ------------------------------------------------------------------------------

class PlaybackLogger:
    def __init__(self, folder, seconds, mode, logdir, brightness):
        self.folder = os.path.abspath(folder)
        self.seconds = seconds
        self.mode = mode
        self.brightness = brightness
        self.logdir = os.path.abspath(logdir)
        self.mpv_home = self.log_path("mpv-home")
        self.socket_path = self.log_path("mpv.sock")
        self.is_root = os.geteuid() == 0
        self.user = pwd.getpwuid(os.stat(self.folder).st_uid)  # mpv runs as the folder's owner
        self.player = None
        self.log_followers = []
        self.kernel_log = None
        self.original_printk = None

    def log_path(self, name):
        return os.path.join(self.logdir, name)

    def run(self):
        self.prepare_logdir()
        try:
            self.follow_kernel_log()
            if self.is_root:
                self.start_heartbeat()
                self.follow_firmware_logs()
            if self.brightness < 100:
                set_brightness(self.brightness)
            self.start_player()
            self.start_probes()
            self.log_until_done()
        finally:
            self.clean_up()

    # Setup

    def prepare_logdir(self):
        os.makedirs(self.mpv_home, exist_ok=True)
        if os.path.exists(self.log_path("stop")):
            os.unlink(self.log_path("stop"))
        write(os.path.join(self.mpv_home, "mpv.conf"),
              f"log-file={self.log_path('mpv.log')}\ninput-ipc-server={self.socket_path}\n")
        if self.is_root:
            for path in (self.logdir, self.mpv_home):
                os.chown(path, self.user.pw_uid, self.user.pw_gid)
        self.health = open(self.log_path("health.log"), "w")

    def follow(self, command, log_name):
        """Keep a command running that writes to its own log."""
        with open(self.log_path(log_name), "w") as log:
            self.log_followers.append(
                subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT))

    def follow_kernel_log(self):
        self.follow(["dmesg", "-w"], "kernel.log")

    def follow_firmware_logs(self):
        self.follow(["vclog", "--follow", "--msg"], "firmware.log")
        self.follow(["vclog", "--follow", "--assert"], "firmware-assert.log")

    def start_heartbeat(self):
        self.original_printk = read(PRINTK).split()[0]
        write(PRINTK, SHOW_ALL_MESSAGES)
        self.kernel_log = open("/dev/kmsg", "w")

    def start_player(self):
        command = [f"{self.user.pw_dir}/bin/tv.sh", self.folder]
        if self.mode == "old":
            command = ["mpv", "--profile=fast", "--hwdec=v4l2m2m-copy", "--really-quiet",
                       "--no-terminal", "--fs", "--loop-playlist", self.folder]
        name = self.user.pw_name
        env = dict(os.environ, HOME=self.user.pw_dir, USER=name, LOGNAME=name,
                   MPV_HOME=self.mpv_home)
        identity = {}
        if self.is_root:  # mpv itself doesn't run as root
            identity = {"user": self.user.pw_uid, "group": self.user.pw_gid,
                        "extra_groups": os.getgrouplist(name, self.user.pw_gid)}
        self.player = subprocess.Popen(command, stdin=subprocess.DEVNULL, env=env, **identity)

    def start_probes(self):
        self.firmware = Probe(ask_firmware, every=1)
        self.mpv = Probe(MpvClient(self.socket_path).state, every=1)
        self.disk = Probe(self.save_health_log, every=10)
        for probe in (self.firmware, self.mpv, self.disk):
            probe.start()

    def save_health_log(self):
        """Force the log onto the SD card. The time this takes shows how the card is doing."""
        os.fsync(self.health.fileno())

    # Logging

    def log_until_done(self):
        self.write_health(f"mode {self.mode}, root {self.is_root}, "
                          f"brightness {self.brightness:g}%, player pid {self.player.pid}")
        end = time.monotonic() + self.seconds
        previous = self.take_counters()
        beat = 0
        stuck = "-"
        while not self.finished(end):
            time.sleep(1)
            current = self.take_counters()
            if beat % 5 == 0:
                stuck = stuck_threads(self.player.pid)
            summary = self.summary(previous, current, stuck)
            self.send_heartbeat(summary)
            self.write_health(f"{summary} {self.details(previous, current)}")
            previous = current
            beat += 1
        self.write_health(f"ended, player exit code {self.player.poll()}")

    def finished(self, end):
        return (time.monotonic() >= end or self.player.poll() is not None
                or os.path.exists(self.log_path("stop")))

    def take_counters(self):
        """Running totals; the difference between two of these gives a rate."""
        return {"time": time.monotonic(), "interrupts": interrupt_counts(),
                "player_cpu": cpu_seconds(self.player.pid), "own_cpu": cpu_seconds(os.getpid())}

    def summary(self, previous, current, stuck):
        """The readings that matter most, short enough for the crash recorder."""
        elapsed = current["time"] - previous["time"]
        rates = " ".join(f"{label}={(count - previous['interrupts'][label]) / elapsed:.0f}"
                         for label, count in current["interrupts"].items())
        mpv, firmware = self.mpv.value, self.firmware.value
        drops = "/".join(str(mpv.get(name, "?")) for name in DROP_COUNTERS)
        return (f"pos={rounded(mpv.get('time-pos'), 1)} drop={drops} "
                f"mpv={self.mpv.milliseconds()}ms fw={self.firmware.milliseconds()}ms "
                f"sync={self.disk.milliseconds()}ms {rates} "
                f"thr={firmware.get('throttled', -1):x} "
                f"T={firmware.get('temperature', 0) / 1000:.1f} D={stuck}")

    def details(self, previous, current):
        """Everything else, for health.log only."""
        elapsed = current["time"] - previous["time"]
        player_cpu = 100 * (current["player_cpu"] - previous["player_cpu"]) / elapsed
        own_cpu = 100 * (current["own_cpu"] - previous["own_cpu"]) / elapsed
        mpv, firmware = self.mpv.value, self.firmware.value
        return (f"cpu={player_cpu:.0f}% logger={own_cpu:.0f}% av={rounded(mpv.get('avsync'), 3)} "
                f"V={firmware.get('microvolts', 0) / 1e6:.3f} "
                f"arm={firmware.get('arm_hz', 0) // 1000000}MHz {memory()} "
                f"load={read('/proc/loadavg').split()[0]} "
                f"lowvolt={read(LOW_VOLTAGE_ALARM).strip()} hwdec={mpv.get('hwdec-current')} "
                f"{self.mpv.error} {self.firmware.error}").rstrip()

    def write_health(self, text):
        print(time.strftime("%H:%M:%S"), text, file=self.health, flush=True)

    def send_heartbeat(self, text):
        if self.kernel_log is None:
            return
        try:
            self.kernel_log.write(f"<6>ctv {text[:HEARTBEAT_MAX]}\n")
            self.kernel_log.flush()
        except OSError:
            pass  # a missed heartbeat shouldn't end the run

    # Ending

    def clean_up(self):
        for process in (self.player, *self.log_followers):
            if process:
                process.terminate()
        if self.original_printk:
            write(PRINTK, self.original_printk)
        if self.brightness < 100:
            self.restore_brightness()

    def restore_brightness(self):
        if self.player:
            self.player.wait(10)  # mpv has to let go of the screen first
        set_brightness(100)


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("seconds", type=float)
    parser.add_argument("mode", choices=("new", "old"))
    parser.add_argument("logdir")
    parser.add_argument("--brightness", type=float, default=100, metavar="PERCENT",
                        help="dim the picture, e.g. 10 (default 100)")
    return parser.parse_args()


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))  # so clean_up still runs
    PlaybackLogger(**vars(parse_arguments())).run()


if __name__ == "__main__":
    main()
