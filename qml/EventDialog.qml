import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ThemedDialog {
    id: root
    title: "Add event"
    width: Math.min(560, parent ? parent.width - 40 : 560)

    property int editingEventId: -1
    property int selectedMainId: 0
    property int selectedSubId: 0

    signal statusUpdated(string message)

    function openAdd(defaultMainId) {
        editingEventId = -1
        title = "Add event"
        const mains = backend.mainCategories
        const mainId = defaultMainId > 0 ? defaultMainId : (mains.length > 0 ? mains[0].id : 0)
        setDialogMain(mainId)
        setDialogSub(0)
        dateField.text = backend.currentDate()
        timeField.text = ""
        notesField.text = ""
        open()
    }

    function openEdit(eventId, mainId, subId, eventDate, eventTime, notes) {
        editingEventId = eventId
        title = "Edit event"
        setDialogMain(mainId)
        setDialogSub(subId)
        dateField.text = eventDate
        timeField.text = eventTime
        notesField.text = notes
        open()
    }

    function setDialogMain(mainId) {
        selectedMainId = mainId
        backend.refreshSubCategories(mainId)
        const list = backend.mainCategories
        mainCombo.currentIndex = -1
        for (let i = 0; i < list.length; i++) {
            if (list[i].id === mainId) { mainCombo.currentIndex = i; break }
        }
        subCombo.currentIndex = -1
        selectedSubId = 0
    }

    function setDialogSub(subId) {
        selectedSubId = subId
        const list = backend.subCategories
        subCombo.currentIndex = -1
        for (let i = 0; i < list.length; i++) {
            if (list[i].id === subId) { subCombo.currentIndex = i; break }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        Label { text: "Main category"; color: theme.textMuted; font.pixelSize: 12 }
        ComboBox {
            id: mainCombo
            Layout.fillWidth: true
            textRole: "name"
            valueRole: "id"
            model: backend.mainCategories
            onActivated: {
                const id = currentValue || 0
                root.selectedMainId = id
                root.selectedSubId = 0
                backend.refreshSubCategories(id)
                subCombo.currentIndex = -1
            }
        }

        Label { text: "Sub-category (optional)"; color: theme.textMuted; font.pixelSize: 12 }
        ComboBox {
            id: subCombo
            Layout.fillWidth: true
            textRole: "name"
            valueRole: "id"
            model: backend.subCategories
            displayText: currentIndex >= 0 ? currentText : "(none)"
            onActivated: root.selectedSubId = currentValue || 0
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Label { text: "Date (YYYY-MM-DD)"; color: theme.textMuted; font.pixelSize: 12 }
                TextField {
                    id: dateField
                    Layout.fillWidth: true
                    placeholderText: "2026-12-16"
                    inputMethodHints: Qt.ImhDigitsOnly
                }
            }
            ColumnLayout {
                Layout.preferredWidth: 160
                spacing: 4
                Label { text: "Time (optional)"; color: theme.textMuted; font.pixelSize: 12 }
                TextField {
                    id: timeField
                    Layout.fillWidth: true
                    placeholderText: "HH:MM (optional)"
                    inputMethodHints: Qt.ImhDigitsOnly
                }
            }
            ToolButton {
                Layout.alignment: Qt.AlignBottom
                icon.source: root.iconUrl("clock")
                icon.color: theme.accent
                onClicked: {
                    dateField.text = backend.currentDate()
                    timeField.text = backend.currentTime()
                }
                ToolTip.visible: hovered
                ToolTip.text: "Set to now"
            }
        }

        Label { text: "Notes"; color: theme.textMuted; font.pixelSize: 12 }
        TextField {
            id: notesField
            Layout.fillWidth: true
            placeholderText: "Optional details..."
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 8
            spacing: 4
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
                icon.width: 22; icon.height: 22
                onClicked: {
                    const mainId = mainCombo.currentValue || 0
                    const subId = subCombo.currentValue || 0
                    const ok = root.editingEventId === -1
                        ? backend.addEvent(mainId, subId, dateField.text, timeField.text, notesField.text)
                        : backend.updateEvent(root.editingEventId, mainId, subId, dateField.text, timeField.text, notesField.text)
                    root.statusUpdated(backend.status)
                    if (ok) root.close()
                }
                ToolTip.visible: hovered
                ToolTip.text: root.editingEventId === -1 ? "Add" : "Save"
            }
        }
    }
}
