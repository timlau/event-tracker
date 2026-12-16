import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ThemedDialog {
    id: root
    title: "Manage categories"
    width: Math.min(720, parent ? parent.width - 40 : 720)
    height: Math.min(620, parent ? parent.height - 60 : 620)

    property string editingNodeKey: ""
    property string editingText: ""
    property string feedbackText: ""
    property bool feedbackIsError: false

    signal statusUpdated(string message)
    signal requestAddSubCategory(int mainId, string mainName)
    signal requestDeleteCategory(string nodeType, int categoryId, string categoryLabel, int subCount)
    signal dialogClosed()

    header: Item {
        implicitHeight: 54
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 20
            anchors.rightMargin: 10
            anchors.topMargin: 10
            Label {
                text: root.title
                font.pixelSize: 20
                font.weight: Font.Medium
                color: theme.textPrimary
                Layout.fillWidth: true
            }
            ToolButton {
                icon.source: root.iconUrl("x")
                icon.color: theme.textMuted
                onClicked: root.close()
                ToolTip.visible: hovered
                ToolTip.text: "Close"
            }
        }
    }

    function refreshLists() {
        editingNodeKey = ""
        editingText = ""
        feedbackText = ""
        feedbackIsError = false
        backend.refreshMainCategories()
    }

    function setFeedback(msg, isError) {
        feedbackText = msg
        feedbackIsError = !!isError
        statusUpdated(msg)
    }

    function createMainCategory() {
        const id = backend.addMainCategory(newMainField.text)
        if (id > 0) {
            newMainField.text = ""
            setFeedback(backend.status, false)
        } else {
            setFeedback(backend.status, true)
        }
    }

    function startEdit(nodeKey, currentName) {
        editingText = currentName
        editingNodeKey = nodeKey
        feedbackText = ""
        feedbackIsError = false
    }

    function cancelEdit() {
        editingNodeKey = ""
        editingText = ""
    }

    function commitEdit(nodeType, mainId, subId, newName) {
        const ok = nodeType === "main"
            ? backend.renameMainCategory(mainId, newName)
            : backend.renameSubCategory(subId, newName)
        if (ok) {
            editingNodeKey = ""
            editingText = ""
            setFeedback(backend.status, false)
        } else {
            setFeedback(backend.status, true)
        }
    }

    onClosed: {
        editingNodeKey = ""
        editingText = ""
        feedbackText = ""
        feedbackIsError = false
        dialogClosed()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        Label {
            text: "Organize main categories and sub-categories. Renaming a category updates all linked events."
            wrapMode: Text.WordWrap
            color: theme.textMuted
            font.pixelSize: 12
            Layout.fillWidth: true
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 6

            TextField {
                id: newMainField
                Layout.fillWidth: true
                placeholderText: "New main category..."
                onAccepted: root.createMainCategory()
            }
            ToolButton {
                icon.source: root.iconUrl("plus")
                icon.color: theme.accent
                onClicked: root.createMainCategory()
                ToolTip.visible: hovered
                ToolTip.text: "Add main category"
            }

            Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 28; color: theme.dividerColor }

            ToolButton {
                icon.source: root.iconUrl("expand")
                icon.color: theme.textSecondary
                onClicked: backend.expandAllCategories()
                ToolTip.visible: hovered
                ToolTip.text: "Expand all"
            }
            ToolButton {
                icon.source: root.iconUrl("minimize-2")
                icon.color: theme.textSecondary
                onClicked: backend.collapseAllCategories()
                ToolTip.visible: hovered
                ToolTip.text: "Collapse all"
            }
        }

        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: theme.dividerColor }

        ListView {
            id: categoryTreeView
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: backend.categoriesModel
            spacing: 4
            boundsBehavior: Flickable.StopAtBounds

            delegate: Rectangle {
                id: catRow
                required property string nodeType
                required property string nodeKey
                required property int level
                required property bool expanded
                required property bool hasChildren
                required property int mainCategoryId
                required property int subCategoryId
                required property string name
                required property int eventCount
                required property int subCount

                readonly property bool isEditing: root.editingNodeKey === nodeKey
                width: ListView.view.width
                height: nodeType === "main" ? 50 : 44
                radius: 10
                color: nodeType === "main" ? theme.mainRowBackground : theme.subSurfaceBackground
                border.color: nodeType === "main" ? theme.mainRowBorder : theme.borderColor

                MouseArea {
                    anchors.fill: parent
                    anchors.rightMargin: catRow.isEditing ? 96 : (catRow.nodeType === "main" ? 132 : 92)
                    acceptedButtons: Qt.LeftButton
                    onClicked: {
                        if (!catRow.isEditing && catRow.hasChildren) {
                            backend.toggleCategoryNode(catRow.nodeKey)
                        }
                    }
                    onDoubleClicked: {
                        if (!catRow.isEditing) {
                            root.startEdit(catRow.nodeKey, catRow.name)
                        }
                    }
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 10
                    anchors.rightMargin: 6
                    spacing: 6

                    Item { Layout.preferredWidth: catRow.level * 24; Layout.preferredHeight: 1 }

                    ToolButton {
                        visible: catRow.hasChildren
                        icon.source: root.iconUrl(catRow.expanded ? "chevron-down" : "chevron-right")
                        icon.color: theme.textSecondary
                        icon.width: 18; icon.height: 18
                        onClicked: backend.toggleCategoryNode(catRow.nodeKey)
                        Layout.preferredWidth: 34
                        Layout.preferredHeight: 34
                        padding: 4
                    }
                    Item { visible: !catRow.hasChildren; Layout.preferredWidth: 34; Layout.preferredHeight: 1 }

                    Rectangle {
                        Layout.preferredWidth: 8
                        Layout.preferredHeight: 8
                        radius: 4
                        color: catRow.nodeType === "main" ? theme.accent : theme.textMuted
                    }

                    Label {
                        visible: !catRow.isEditing
                        text: catRow.name
                        font.pixelSize: catRow.nodeType === "main" ? 15 : 14
                        font.bold: catRow.nodeType === "main"
                        color: catRow.nodeType === "main" ? theme.mainCategoryText : theme.textSecondary
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }

                    Label {
                        visible: !catRow.isEditing
                        text: catRow.eventCount === 1 ? "1 event" : (catRow.eventCount + " events")
                        color: theme.textMuted
                        font.pixelSize: 12
                        Layout.rightMargin: 4
                    }

                    RowLayout {
                        visible: !catRow.isEditing
                        spacing: 0

                        ToolButton {
                            visible: catRow.nodeType === "main"
                            icon.source: root.iconUrl("plus")
                            icon.color: theme.accent
                            icon.width: 18; icon.height: 18
                            onClicked: root.requestAddSubCategory(catRow.mainCategoryId, catRow.name)
                            ToolTip.visible: hovered
                            ToolTip.text: "Add sub-category"
                        }
                        ToolButton {
                            icon.source: root.iconUrl("pencil")
                            icon.color: theme.textSecondary
                            icon.width: 18; icon.height: 18
                            onClicked: root.startEdit(catRow.nodeKey, catRow.name)
                            ToolTip.visible: hovered
                            ToolTip.text: "Edit category"
                        }
                        ToolButton {
                            icon.source: root.iconUrl("trash")
                            icon.color: theme.dangerColor
                            icon.width: 18; icon.height: 18
                            opacity: catRow.eventCount > 0 ? 0.38 : 1.0
                            onClicked: {
                                if (catRow.eventCount > 0) {
                                    if (catRow.nodeType === "main") {
                                        backend.deleteMainCategory(catRow.mainCategoryId)
                                    } else {
                                        backend.deleteSubCategory(catRow.subCategoryId)
                                    }
                                    root.setFeedback(backend.status, true)
                                    return
                                }
                                const id = catRow.nodeType === "main" ? catRow.mainCategoryId : catRow.subCategoryId
                                root.requestDeleteCategory(catRow.nodeType, id, catRow.name, catRow.subCount)
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: catRow.eventCount > 0
                                          ? ("In use by " + catRow.eventCount + " event(s)")
                                          : "Delete category"
                        }
                    }

                    TextField {
                        id: inlineEditField
                        visible: catRow.isEditing
                        Layout.fillWidth: true
                        onAccepted: root.commitEdit(catRow.nodeType, catRow.mainCategoryId, catRow.subCategoryId, text)
                        Keys.onEscapePressed: root.cancelEdit()

                        Connections {
                            target: root
                            function onEditingNodeKeyChanged() {
                                if (root.editingNodeKey === catRow.nodeKey) {
                                    inlineEditField.text = root.editingText
                                    inlineEditField.forceActiveFocus()
                                    inlineEditField.selectAll()
                                }
                            }
                        }
                    }

                    RowLayout {
                        visible: catRow.isEditing
                        spacing: 0

                        ToolButton {
                            icon.source: root.iconUrl("check")
                            icon.color: theme.accent
                            icon.width: 18; icon.height: 18
                            onClicked: root.commitEdit(catRow.nodeType, catRow.mainCategoryId, catRow.subCategoryId, inlineEditField.text)
                            ToolTip.visible: hovered
                            ToolTip.text: "Save"
                        }
                        ToolButton {
                            icon.source: root.iconUrl("x")
                            icon.color: theme.textMuted
                            icon.width: 18; icon.height: 18
                            onClicked: root.cancelEdit()
                            ToolTip.visible: hovered
                            ToolTip.text: "Cancel"
                        }
                    }
                }
            }

            Label {
                anchors.centerIn: parent
                visible: categoryTreeView.count === 0
                text: "No categories yet — add one above"
                color: theme.textMuted
                font.pixelSize: 15
            }
        }

        Label {
            visible: root.feedbackText.length > 0
            text: root.feedbackText
            color: root.feedbackIsError ? theme.dangerColor : theme.textMuted
            font.pixelSize: 12
            elide: Text.ElideRight
            Layout.fillWidth: true
        }
    }
}
