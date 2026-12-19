import bpy
import sys
import platform
import json

report = {
    "blender": bpy.app.version_string,
    "python": sys.version,
    "platform": platform.platform(),
    "architecture": platform.machine(),
    "background": bpy.app.background,
    "devices": [],
}

try:
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.refresh_devices()

    report["devices"] = [
        {
            "name": device.name,
            "type": device.type,
            "id": device.id,
            "enabled": device.use,
        }
        for device in preferences.devices
    ]
except Exception as exc:
    report["device_error"] = str(exc)

print(json.dumps(report, indent=2))
