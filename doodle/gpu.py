"""Background sampler for the one Radeon GPU the engine runs on, via amdsmi."""

import collections
import threading
import time

import amdsmi

INTERVAL_S = 0.25
HISTORY = 240


def _bus(bdf):
    return int(bdf.split(":")[1], 16)


def vram_used_by_bus():
    amdsmi.amdsmi_init()
    return {_bus(amdsmi.amdsmi_get_gpu_device_bdf(h)): amdsmi.amdsmi_get_gpu_vram_usage(h)["vram_used"]
            for h in amdsmi.amdsmi_get_processor_handles()}


class GpuMonitor(threading.Thread):
    def __init__(self, pci_bus):
        super().__init__(daemon=True)
        amdsmi.amdsmi_init()
        handles = {_bus(amdsmi.amdsmi_get_gpu_device_bdf(h)): h for h in amdsmi.amdsmi_get_processor_handles()}
        self.handle = handles[pci_bus]
        self.history = collections.deque(maxlen=HISTORY)
        self.latest = {}

    def sample(self):
        h = self.handle
        activity = amdsmi.amdsmi_get_gpu_activity(h)
        vram = amdsmi.amdsmi_get_gpu_vram_usage(h)
        power = amdsmi.amdsmi_get_power_info(h)
        temp = amdsmi.amdsmi_get_temp_metric(
            h, amdsmi.AmdSmiTemperatureType.EDGE, amdsmi.AmdSmiTemperatureMetric.CURRENT)
        return {
            "util": activity["gfx_activity"],
            "vram_used_mb": vram["vram_used"],
            "vram_total_mb": vram["vram_total"],
            "power_w": power["socket_power"],
            "power_limit_w": power["power_limit"] // 1_000_000,
            "temp_c": temp,
        }

    def run(self):
        while True:
            try:
                s = self.sample()
                self.latest = s
                self.history.append(s["util"])
            except amdsmi.AmdSmiException:
                pass
            time.sleep(INTERVAL_S)

    def snapshot(self):
        return {**self.latest, "util_history": list(self.history)}
