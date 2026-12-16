import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ThemedDialog {
    id: root
    width: Math.min(440, parent ? parent.width - 40 : 440)

    property string message: ""
    signal confirmed()

    function openConfirm(dialogTitle, bodyMessage) {
        title = dialogTitle
        message = bodyMessage
        open()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 14

        Label {
            text: root.message
            color: theme.textPrimary
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            ToolButton {
                icon.source: root.iconUrl("x")
                icon.color: theme.textMuted
                onClicked: root.close()
                ToolTip.visible: hovered
                ToolTip.text: "Cancel"
            }
            ToolButton {
                icon.source: root.iconUrl("trash")
                icon.color: theme.dangerColor
                onClicked: {
                    root.confirmed()
                    root.close()
                }
                ToolTip.visible: hovered
                ToolTip.text: "Delete"
            }
        }
    }
}
