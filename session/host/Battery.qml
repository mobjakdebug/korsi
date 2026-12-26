import QtQuick
import Quickshell.Services.UPower

Item {
    readonly property var device: UPower.displayDevice
    // UPower's aggregate display device can omit the per-battery PowerSupply flag.
    readonly property int percent: device && device.isPresent && device.type === UPowerDeviceType.Battery
        ? Math.min(100, Math.max(0, Math.round(device.percentage * 100))) : -1
    readonly property bool charging: percent >= 0 && device.state === UPowerDeviceState.Charging
}
