import QtQuick

InstallerWindow {
    id: window
    property string account: "aurora"
    property bool preview: true
    property string outcome: ""
    signal recordRequested()
    title: panel.fa ? "کرسی · بازبینی نصب" : "Korsi · Installation review"
    minimumHeight: 370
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
