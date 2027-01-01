import QtQuick

// Always sample-only. The Quickshell entry point owns the separate VM handoff.
InstallerWindow {
    id: window
    signal printSample()
    title: plan.fa ? "کرسی · پیش‌نمایش طرح دیسک" : "Korsi · Disk planner preview"
    minimumHeight: 370
    InstallPlan {
        id: plan
        anchors.fill: parent
        sample: true
        onDismiss: window.close()
        onPrintPlan: { window.printSample(); window.close() }
    }
}
