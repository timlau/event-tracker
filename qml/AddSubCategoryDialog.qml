import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ThemedDialog {
    id: root
    title: "Add sub-category"
    width: Math.min(440, parent ? parent.width - 40 : 440)

    property int targetMainId: 0
    property string targetMainName: ""

    signal feedback(string message, bool isError)

    function openFor(mainId, mainName) {
        targetMainId = mainId
        targetMainName = mainName
        newSubField.text = ""
        open()
    }

    function submit() {
        const trimmed = newSubField.text.trim()
        const id = backend.addSubCategory(targetMainId, newSubField.text)
        if (id > 0) {
            feedback(backend.status, false)
            close()
        } else {
            feedback(backend.status, true)
            if (trimmed.length > 0) close()
        }
    }

    onOpened: newSubField.forceActiveFocus()

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        Label {
            text: "Parent category: " + root.targetMainName
            color: theme.textMuted
            font.pixelSize: 12
            elide: Text.ElideRight
            Layout.fillWidth: true
        }
        TextField {
            id: newSubField
            Layout.fillWidth: true
            placeholderText: "Sub-category name"
            onAccepted: root.submit()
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
                icon.source: root.iconUrl("check")
                icon.color: theme.accent
                onClicked: root.submit()
                ToolTip.visible: hovered
                ToolTip.text: "Add"
            }
        }
    }
}
