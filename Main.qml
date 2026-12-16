import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

import "qml"

ApplicationWindow {
    id: window
    width: 1180
    height: 820
    visible: true
    title: "Event Tracker"
    color: theme.windowBackground

    Material.theme: theme.light ? Material.Light : Material.Dark
    Material.accent: theme.accent
    Material.primary: theme.accent
    Material.background: theme.surfaceBackground
    Material.foreground: theme.textPrimary

    property int selectedMainId: 0
    property int pendingDeleteEventId: -1
    property string pendingDeleteCatType: ""
    property int pendingDeleteCatId: 0

    function iconUrl(name) {
        return "file://" + appDir + "/icons/" + name + ".svg"
    }

    function setStatus(msg) {
        statusLabel.text = msg
    }

    header: ToolBar {
        Material.background: theme.accent
        Material.foreground: theme.accentForeground
        padding: 6
        RowLayout {
            anchors.fill: parent
            spacing: 4

            Image {
                source: window.iconUrl("event-tracker")
                Layout.leftMargin: 8
                Layout.rightMargin: 4
                Layout.preferredWidth: 30
                Layout.preferredHeight: 30
                sourceSize: Qt.size(60, 60)
                fillMode: Image.PreserveAspectFit
                smooth: true
            }

            Label {
                text: "Event Tracker"
                font.pixelSize: 20
                font.bold: true
                color: theme.accentForeground
            }

            Item { Layout.fillWidth: true }

            Label {
                text: backend.summary
                color: theme.accentForeground
                opacity: 0.85
                font.pixelSize: 13
                elide: Text.ElideRight
                Layout.maximumWidth: 420
            }

            ToolButton {
                id: addBtn
                icon.source: window.iconUrl("plus")
                icon.color: theme.accentForeground
                onClicked: eventDialog.openAdd(window.selectedMainId)
                ToolTip.visible: hovered
                ToolTip.text: "Add event"
            }
            ToolButton {
                icon.source: window.iconUrl("settings-2")
                icon.color: theme.accentForeground
                onClicked: {
                    categoryDialog.refreshLists()
                    categoryDialog.open()
                }
                ToolTip.visible: hovered
                ToolTip.text: "Manage categories"
            }
            ToolButton {
                icon.source: window.iconUrl("x")
                icon.color: theme.accentForeground
                onClicked: window.close()
                ToolTip.visible: hovered
                ToolTip.text: "Close"
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12

        // --- Filter + tree card ---
        Pane {
            Layout.fillWidth: true
            Layout.fillHeight: true
            padding: 14
            Material.elevation: 1
            background: Rectangle {
                color: theme.surfaceBackground
                radius: 12
                border.color: theme.borderColor
                border.width: 1
            }

            ColumnLayout {
                anchors.fill: parent
                spacing: 10

                // Filter row
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    ToolButton {
                        Layout.preferredWidth: 22
                        Layout.preferredHeight: 22
                        padding: 0
                        hoverEnabled: false
                        focusPolicy: Qt.NoFocus
                        background: Item {}
                        icon.source: window.iconUrl("sliders-horizontal")
                        icon.color: theme.textMuted
                        icon.width: 18; icon.height: 18
                    }

                    ComboBox {
                        id: filterMainCombo
                        Layout.preferredWidth: 200
                        textRole: "name"
                        valueRole: "id"
                        model: {
                            const arr = [{id: 0, name: "All categories"}]
                            const cats = backend.mainCategories
                            for (let i = 0; i < cats.length; i++) arr.push(cats[i])
                            return arr
                        }
                        onActivated: {
                            backend.filterMainCategoryId = currentValue || 0
                            filterSubCombo.currentIndex = 0
                        }
                    }

                    ComboBox {
                        id: filterSubCombo
                        Layout.preferredWidth: 220
                        textRole: "name"
                        valueRole: "id"
                        model: {
                            const arr = [{id: 0, name: "All sub-categories"}]
                            const subs = backend.filterSubCategories
                            for (let i = 0; i < subs.length; i++) {
                                let label = subs[i].name
                                if (backend.filterMainCategoryId === 0 && subs[i].mainName)
                                    label = subs[i].mainName + " / " + subs[i].name
                                arr.push({id: subs[i].id, name: label})
                            }
                            return arr
                        }
                        onActivated: backend.filterSubCategoryId = currentValue || 0
                    }

                    TextField {
                        id: searchField
                        Layout.fillWidth: true
                        placeholderText: "Search notes or category..."
                        leftPadding: 10
                        onAccepted: backend.searchText = text
                    }

                    ToolButton {
                        icon.source: window.iconUrl("search")
                        icon.color: theme.textSecondary
                        onClicked: backend.searchText = searchField.text
                        ToolTip.visible: hovered
                        ToolTip.text: "Apply search"
                    }
                    ToolButton {
                        icon.source: window.iconUrl("x")
                        icon.color: theme.textMuted
                        onClicked: {
                            searchField.text = ""
                            filterMainCombo.currentIndex = 0
                            filterSubCombo.currentIndex = 0
                            backend.filterMainCategoryId = 0
                            backend.filterSubCategoryId = 0
                            backend.searchText = ""
                        }
                        ToolTip.visible: hovered
                        ToolTip.text: "Clear filters"
                    }

                    Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 28; color: theme.dividerColor }

                    ToolButton {
                        icon.source: window.iconUrl("expand")
                        icon.color: theme.textSecondary
                        onClicked: backend.expandAll()
                        ToolTip.visible: hovered
                        ToolTip.text: "Expand all"
                    }
                    ToolButton {
                        icon.source: window.iconUrl("minimize-2")
                        icon.color: theme.textSecondary
                        onClicked: backend.collapseAll()
                        ToolTip.visible: hovered
                        ToolTip.text: "Collapse all"
                    }
                }

                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: theme.dividerColor }

                // Header
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: 8
                    Layout.rightMargin: 8
                    spacing: 8
                    Label { text: "Category / Event"; font.pixelSize: 12; font.bold: true; color: theme.textMuted; Layout.preferredWidth: 380 }
                    Label { text: "Times"; font.pixelSize: 12; font.bold: true; color: theme.textMuted; Layout.preferredWidth: 70; horizontalAlignment: Text.AlignHCenter }
                    Label { text: "Frequency"; font.pixelSize: 12; font.bold: true; color: theme.textMuted; Layout.preferredWidth: 220 }
                    Label { text: "Notes"; font.pixelSize: 12; font.bold: true; color: theme.textMuted; Layout.fillWidth: true }
                    Label { text: ""; Layout.preferredWidth: 96 }
                }

                // Tree list
                ListView {
                    id: treeView
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: backend.eventsModel
                    spacing: 4
                    boundsBehavior: Flickable.StopAtBounds

                    delegate: Rectangle {
                        id: eventRow
                        required property string nodeType
                        required property string nodeKey
                        required property int level
                        required property bool expanded
                        required property bool hasChildren
                        required property string mainCategory
                        required property string subCategory
                        required property int mainCategoryId
                        required property int subCategoryId
                        required property int eventId
                        required property string eventDate
                        required property string eventTime
                        required property string notes
                        required property int count
                        required property string frequency
                        required property string label

                        width: ListView.view.width
                        height: nodeType === "event" ? 48 : 52
                        radius: 10
                        color: nodeType === "main" ? theme.mainRowBackground
                             : nodeType === "sub" ? theme.subSurfaceBackground
                             : theme.surfaceBackground
                        border.color: nodeType === "main" ? theme.mainRowBorder : theme.borderColor

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 6
                            spacing: 8

                            RowLayout {
                                Layout.preferredWidth: 380
                                spacing: 4
                                Item { Layout.preferredWidth: eventRow.level * 24; Layout.preferredHeight: 1 }

                                ToolButton {
                                    visible: eventRow.hasChildren
                                    icon.source: window.iconUrl(eventRow.expanded ? "chevron-down" : "chevron-right")
                                    icon.color: theme.textSecondary
                                    icon.width: 18; icon.height: 18
                                    onClicked: backend.toggleNode(eventRow.nodeKey)
                                    Layout.preferredWidth: 34
                                    Layout.preferredHeight: 34
                                    padding: 4
                                }
                                Item { visible: !eventRow.hasChildren; Layout.preferredWidth: 34; Layout.preferredHeight: 1 }

                                Rectangle {
                                    visible: eventRow.nodeType !== "event"
                                    Layout.preferredWidth: 8
                                    Layout.preferredHeight: 8
                                    radius: 4
                                    color: eventRow.nodeType === "main" ? theme.accent : theme.textMuted
                                }

                                Label {
                                    text: eventRow.nodeType === "event"
                                          ? (eventRow.eventTime.length > 0 ? (eventRow.eventDate + "  " + eventRow.eventTime) : eventRow.eventDate)
                                          : eventRow.label
                                    font.pixelSize: eventRow.nodeType === "main" ? 15 : 14
                                    font.bold: eventRow.nodeType !== "event"
                                    color: eventRow.nodeType === "main" ? theme.mainCategoryText
                                         : eventRow.nodeType === "sub" ? theme.textSecondary
                                         : theme.textPrimary
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                            }

                            Label {
                                text: eventRow.nodeType === "event" ? "" : eventRow.count
                                Layout.preferredWidth: 70
                                horizontalAlignment: Text.AlignHCenter
                                font.bold: eventRow.nodeType === "main"
                                font.pixelSize: 14
                                color: theme.textPrimary
                            }

                            Label {
                                text: eventRow.nodeType === "event" ? "" : eventRow.frequency
                                Layout.preferredWidth: 220
                                color: theme.textMuted
                                font.pixelSize: 13
                                elide: Text.ElideRight
                            }

                            Label {
                                text: eventRow.nodeType === "event"
                                      ? eventRow.notes
                                      : (eventRow.nodeType === "sub" && eventRow.subCategory.length === 0 ? "Events without a sub-category" : "")
                                Layout.fillWidth: true
                                color: theme.textMuted
                                font.pixelSize: 13
                                elide: Text.ElideRight
                            }

                            RowLayout {
                                Layout.preferredWidth: 96
                                spacing: 0
                                visible: eventRow.nodeType === "event"

                                ToolButton {
                                    icon.source: window.iconUrl("pencil")
                                    icon.color: theme.textSecondary
                                    icon.width: 18; icon.height: 18
                                    onClicked: eventDialog.openEdit(
                                        eventRow.eventId,
                                        eventRow.mainCategoryId,
                                        eventRow.subCategoryId,
                                        eventRow.eventDate,
                                        eventRow.eventTime,
                                        eventRow.notes
                                    )
                                    ToolTip.visible: hovered
                                    ToolTip.text: "Edit"
                                }
                                ToolButton {
                                    icon.source: window.iconUrl("trash")
                                    icon.color: theme.dangerColor
                                    icon.width: 18; icon.height: 18
                                    onClicked: {
                                        window.pendingDeleteEventId = eventRow.eventId
                                        const when = eventRow.eventDate + (eventRow.eventTime.length > 0 ? " " + eventRow.eventTime : "")
                                        const cat = eventRow.mainCategory + (eventRow.subCategory.length > 0 ? " / " + eventRow.subCategory : "")
                                        confirmDeleteEventDialog.openConfirm("Delete event", "Delete this event?\n\n" + cat + " on " + when)
                                    }
                                    ToolTip.visible: hovered
                                    ToolTip.text: "Delete"
                                }
                            }
                            Item { visible: eventRow.nodeType !== "event"; Layout.preferredWidth: 96; Layout.preferredHeight: 1 }
                        }

                        MouseArea {
                            anchors.fill: parent
                            anchors.rightMargin: 110
                            acceptedButtons: Qt.LeftButton
                            onClicked: {
                                if (eventRow.hasChildren) backend.toggleNode(eventRow.nodeKey)
                            }
                            onDoubleClicked: {
                                if (eventRow.nodeType === "event") {
                                    eventDialog.openEdit(
                                        eventRow.eventId,
                                        eventRow.mainCategoryId,
                                        eventRow.subCategoryId,
                                        eventRow.eventDate,
                                        eventRow.eventTime,
                                        eventRow.notes
                                    )
                                } else if (eventRow.hasChildren) {
                                    backend.toggleNode(eventRow.nodeKey)
                                }
                            }
                        }
                    }

                    Label {
                        anchors.centerIn: parent
                        visible: treeView.count === 0
                        text: "No events found"
                        color: theme.textMuted
                        font.pixelSize: 16
                    }
                }
            }
        }

        // Status bar
        Label {
            id: statusLabel
            text: "Ready"
            color: theme.textMuted
            font.pixelSize: 12
            elide: Text.ElideMiddle
            Layout.fillWidth: true
            Layout.leftMargin: 4
        }
    }

    EventDialog {
        id: eventDialog
        onStatusUpdated: (msg) => window.setStatus(msg)
    }

    CategoryManagerDialog {
        id: categoryDialog
        onStatusUpdated: (msg) => window.setStatus(msg)
        onRequestAddSubCategory: (mainId, mainName) => addSubCategoryDialog.openFor(mainId, mainName)
        onRequestDeleteCategory: (nodeType, categoryId, categoryLabel, subCount) => {
            window.pendingDeleteCatType = nodeType
            window.pendingDeleteCatId = categoryId
            const kind = nodeType === "main" ? "main category" : "sub-category"
            let msg = "Delete " + kind + " '" + categoryLabel + "'?"
            if (nodeType === "main" && subCount > 0) {
                msg += "\n\nThis will also remove " + subCount + " unused sub-categor" + (subCount === 1 ? "y." : "ies.")
            }
            confirmDeleteCategoryDialog.openConfirm("Delete category", msg)
        }
        onDialogClosed: {
            backend.refreshMainCategories()
            backend.refreshSubCategories(window.selectedMainId)
            backend.refreshEvents()
        }
    }

    AddSubCategoryDialog {
        id: addSubCategoryDialog
        onFeedback: (msg, isError) => categoryDialog.setFeedback(msg, isError)
    }

    ConfirmDeleteDialog {
        id: confirmDeleteCategoryDialog
        onConfirmed: {
            const ok = window.pendingDeleteCatType === "main"
                ? backend.deleteMainCategory(window.pendingDeleteCatId)
                : backend.deleteSubCategory(window.pendingDeleteCatId)
            categoryDialog.setFeedback(backend.status, !ok)
        }
    }

    ConfirmDeleteDialog {
        id: confirmDeleteEventDialog
        onConfirmed: {
            if (window.pendingDeleteEventId >= 0) {
                backend.deleteEvent(window.pendingDeleteEventId)
                window.setStatus(backend.status)
            }
        }
    }

    Component.onCompleted: {
        const mains = backend.mainCategories
        if (mains.length > 0) {
            selectedMainId = mains[0].id
        }
        filterMainCombo.currentIndex = 0
        filterSubCombo.currentIndex = 0
    }
}
