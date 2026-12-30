import QtQuick
import "../forma" as F

Window {
    id: window
    property string account: "aurora"
    property bool preview: true
    property string outcome: ""
    signal recordRequested()
    title: panel.fa ? "کرسی · بازبینی نصب" : "Korsi · Installation review"
    minimumWidth: 380; minimumHeight: 370
    width: Math.max(minimumWidth, Math.min(780, Screen.width - 48))
    height: Math.max(minimumHeight, Math.min(630, Screen.height - 80))
    visible: true
    color: F.Style.bg
    InstallReview {
        id: panel
        anchors.fill: parent
        account: window.account
        preview: window.preview
        outcome: window.outcome
        onDismiss: window.close()
        onRecordRequested: window.recordRequested()
    }
}
