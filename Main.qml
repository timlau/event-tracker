import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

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

    property int editingEventId: -1
    property int selectedMainId: 0
    property int selectedSubId: 0

    function iconUrl(name) {
        return "file://" + appDir + "/icons/" + name + ".svg"
    }

    function setStatus(msg) {
        statusLabel.text = msg
    }

    function mainNameById(id) {
        var list = backend.mainCategories
        for (var i = 0; i < list.length; i++) {
            if (list[i].id === id) return list[i].name
        }
        return ""
    }

    function subNameById(id) {
        var list = backend.subCategories
        for (var i = 0; i < list.length; i++) {
            if (list[i].id === id) return list[i].name
        }
        // also search filter list as fallback
        var fl = backend.filterSubCategories
        for (var j = 0; j < fl.length; j++) {
            if (fl[j].id === id) return fl[j].name
        }
        return ""
    }

    function openAddDialog() {
        editingEventId = -1
        eventDialog.title = "Add event"
        // default to first category if none selected
        var mains = backend.mainCategories
        var mainId = selectedMainId > 0 ? selectedMainId : (mains.length > 0 ? mains[0].id : 0)
        setDialogMain(mainId)
        setDialogSub(0)
        dateField.text = backend.currentDate()
        timeField.text = ""
        notesField.text = ""
        eventDialog.open()
    }

    function openEditDialog(eventId, mainId, subId, eventDate, eventTime, notes) {
        editingEventId = eventId
        eventDialog.title = "Edit event"
        setDialogMain(mainId)
        setDialogSub(subId)
        dateField.text = eventDate
        timeField.text = eventTime
        notesField.text = notes
        eventDialog.open()
    }

    function setDialogMain(mainId) {
        selectedMainId = mainId
        backend.refreshSubCategories(mainId)
        // sync combo
        var list = backend.mainCategories
        mainCombo.currentIndex = -1
        for (var i = 0; i < list.length; i++) {
            if (list[i].id === mainId) { mainCombo.currentIndex = i; break; }
        }
        // clear sub selection when main changes
        subCombo.currentIndex = -1
        selectedSubId = 0
    }

    function setDialogSub(subId) {
        selectedSubId = subId
        var list = backend.subCategories
        subCombo.currentIndex = -1
        for (var i = 0; i < list.length; i++) {
            if (list[i].id === subId) { subCombo.currentIndex = i; break; }
        }
    }

    header: ToolBar {
        Material.background: theme.accent
        Material.foreground: theme.accentForeground
        padding: 6
        RowLayout {
            anchors.fill: parent
            spacing: 4

            ToolButton {
                icon.source: iconUrl("list-tree")
                icon.color: theme.accentForeground
                hoverEnabled: false
                focusPolicy: Qt.NoFocus
                background: Item {}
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
                icon.source: iconUrl("plus")
                icon.color: theme.accentForeground
                onClicked: openAddDialog()
                ToolTip.visible: hovered
                ToolTip.text: "Add event"
            }
            ToolButton {
                icon.source: iconUrl("settings-2")
                icon.color: theme.accentForeground
                onClicked: {
                    categoryDialog.refreshLists()
                    categoryDialog.open()
                }
                ToolTip.visible: hovered
                ToolTip.text: "Manage categories"
            }
            ToolButton {
                icon.source: iconUrl("x")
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

        // --- Stats card ---
        Pane {
            Layout.fillWidth: true
            padding: 14
            Material.elevation: 1
            background: Rectangle {
                color: theme.surfaceBackground
                radius: 12
                border.color: theme.borderColor
                border.width: 1
            }

            RowLayout {
                anchors.fill: parent
                spacing: 12
                Rectangle {
                    width: 36; height: 36; radius: 18
                    color: theme.accentTint
                    ToolButton {
                        anchors.centerIn: parent
                        width: 36; height: 36
                        padding: 0
                        hoverEnabled: false
                        focusPolicy: Qt.NoFocus
                        background: Item {}
                        icon.source: iconUrl("calendar")
                        icon.color: theme.accent
                        icon.width: 18; icon.height: 18
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Label { text: "Overview"; font.pixelSize: 12; color: theme.textMuted }
                    Label {
                        text: backend.stats
                        font.pixelSize: 14
                        color: theme.textPrimary
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }
            }
        }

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
                        implicitWidth: 22; implicitHeight: 22
                        padding: 0
                        hoverEnabled: false
                        focusPolicy: Qt.NoFocus
                        background: Item {}
                        icon.source: iconUrl("sliders-horizontal")
                        icon.color: theme.textMuted
                        icon.width: 18; icon.height: 18
                    }

                    ComboBox {
                        id: filterMainCombo
                        Layout.preferredWidth: 200
                        textRole: "name"
                        valueRole: "id"
                        model: {
                            var arr = [{id: 0, name: "All categories"}]
                            var cats = backend.mainCategories
                            for (var i = 0; i < cats.length; i++) arr.push(cats[i])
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
                            var arr = [{id: 0, name: "All sub-categories"}]
                            var subs = backend.filterSubCategories
                            for (var i = 0; i < subs.length; i++) {
                                var label = subs[i].name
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
                        icon.source: iconUrl("search")
                        icon.color: theme.textSecondary
                        onClicked: backend.searchText = searchField.text
                        ToolTip.visible: hovered
                        ToolTip.text: "Apply search"
                    }
                    ToolButton {
                        icon.source: iconUrl("x")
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

                    Rectangle { width: 1; height: 28; color: theme.dividerColor }

                    ToolButton {
                        icon.source: iconUrl("expand")
                        icon.color: theme.textSecondary
                        onClicked: backend.expandAll()
                        ToolTip.visible: hovered
                        ToolTip.text: "Expand all"
                    }
                    ToolButton {
                        icon.source: iconUrl("minimize-2")
                        icon.color: theme.textSecondary
                        onClicked: backend.collapseAll()
                        ToolTip.visible: hovered
                        ToolTip.text: "Collapse all"
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: theme.dividerColor }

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
                        width: ListView.view.width
                        height: model.nodeType === "event" ? 48 : 52
                        radius: 10
                        color: model.nodeType === "main" ? theme.mainRowBackground
                             : model.nodeType === "sub" ? theme.subSurfaceBackground
                             : theme.surfaceBackground
                        border.color: model.nodeType === "main" ? theme.mainRowBorder : theme.borderColor

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 6
                            spacing: 8

                            // Name column
                            RowLayout {
                                Layout.preferredWidth: 380
                                spacing: 4
                                Item { width: model.level * 24; height: 1 }

                                ToolButton {
                                    visible: model.hasChildren
                                    icon.source: iconUrl(model.expanded ? "chevron-down" : "chevron-right")
                                    icon.color: theme.textSecondary
                                    icon.width: 18; icon.height: 18
                                    onClicked: backend.toggleNode(model.nodeKey)
                                    Layout.preferredWidth: 34
                                    Layout.preferredHeight: 34
                                    padding: 4
                                }
                                Item { visible: !model.hasChildren; width: 34; height: 1 }

                                Rectangle {
                                    visible: model.nodeType !== "event"
                                    width: 8; height: 8; radius: 4
                                    color: model.nodeType === "main" ? theme.accent : theme.textMuted
                                }

                                Label {
                                    text: model.nodeType === "event"
                                          ? (model.eventTime.length > 0 ? (model.eventDate + "  " + model.eventTime) : model.eventDate)
                                          : model.label
                                    font.pixelSize: model.nodeType === "main" ? 15 : 14
                                    font.bold: model.nodeType !== "event"
                                    color: model.nodeType === "main" ? theme.mainCategoryText
                                         : model.nodeType === "sub" ? theme.textSecondary
                                         : theme.textPrimary
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                            }

                            Label {
                                text: model.nodeType === "event" ? "" : model.count
                                Layout.preferredWidth: 70
                                horizontalAlignment: Text.AlignHCenter
                                font.bold: model.nodeType === "main"
                                font.pixelSize: 14
                                color: theme.textPrimary
                            }

                            Label {
                                text: model.nodeType === "event" ? "" : model.frequency
                                Layout.preferredWidth: 220
                                color: theme.textMuted
                                font.pixelSize: 13
                                elide: Text.ElideRight
                            }

                            Label {
                                text: model.nodeType === "event"
                                      ? model.notes
                                      : (model.nodeType === "sub" && model.subCategory.length === 0 ? "Events without a sub-category" : "")
                                Layout.fillWidth: true
                                color: theme.textMuted
                                font.pixelSize: 13
                                elide: Text.ElideRight
                            }

                            RowLayout {
                                Layout.preferredWidth: 96
                                spacing: 0
                                visible: model.nodeType === "event"

                                ToolButton {
                                    icon.source: iconUrl("pencil")
                                    icon.color: theme.textSecondary
                                    icon.width: 18; icon.height: 18
                                    onClicked: {
                                        window.openEditDialog(model.eventId, model.mainCategoryId, model.subCategoryId, model.eventDate, model.eventTime, model.notes)
                                    }
                                    ToolTip.visible: hovered
                                    ToolTip.text: "Edit"
                                }
                                ToolButton {
                                    icon.source: iconUrl("trash")
                                    icon.color: theme.dangerColor
                                    icon.width: 18; icon.height: 18
                                    onClicked: {
                                        confirmDeleteDialog.eventId = model.eventId
                                        var when = model.eventDate + (model.eventTime.length > 0 ? " " + model.eventTime : "")
                                        confirmDeleteDialog.eventLabel = model.mainCategory + (model.subCategory.length > 0 ? " / " + model.subCategory : "") + " on " + when
                                        confirmDeleteDialog.open()
                                    }
                                    ToolTip.visible: hovered
                                    ToolTip.text: "Delete"
                                }
                            }
                            Item { visible: model.nodeType !== "event"; Layout.preferredWidth: 96; height: 1 }
                        }

                        MouseArea {
                            anchors.fill: parent
                            anchors.rightMargin: 110
                            acceptedButtons: Qt.LeftButton
                            onClicked: {
                                if (model.hasChildren) backend.toggleNode(model.nodeKey)
                            }
                            onDoubleClicked: {
                                if (model.nodeType === "event") {
                                    window.openEditDialog(model.eventId, model.mainCategoryId, model.subCategoryId, model.eventDate, model.eventTime, model.notes)
                                } else if (model.hasChildren) {
                                    backend.toggleNode(model.nodeKey)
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

    // --- Add/Edit event dialog ---
    Dialog {
        id: eventDialog
        title: "Add event"
        modal: true
        anchors.centerIn: parent
        width: Math.min(560, window.width - 40)
        padding: 20
        standardButtons: Dialog.NoButton
        Material.roundedScale: Material.MediumScale
        Material.theme: window.Material.theme
        Material.accent: theme.accent
        Material.primary: theme.accent
        Material.background: theme.surfaceBackground
        Material.foreground: theme.textPrimary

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
                    var id = currentValue || 0
                    selectedMainId = id
                    selectedSubId = 0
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
                onActivated: {
                    selectedSubId = currentValue || 0
                }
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
                    icon.source: iconUrl("clock")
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
                    icon.source: iconUrl("x")
                    icon.color: theme.textMuted
                    onClicked: eventDialog.close()
                    ToolTip.visible: hovered
                    ToolTip.text: "Cancel"
                }
                ToolButton {
                    icon.source: iconUrl("check")
                    icon.color: theme.accent
                    icon.width: 22; icon.height: 22
                    onClicked: {
                        var mainId = mainCombo.currentValue || 0
                        var subId = subCombo.currentValue || 0
                        var ok = false
                        if (editingEventId === -1) {
                            ok = backend.addEvent(mainId, subId, dateField.text, timeField.text, notesField.text)
                        } else {
                            ok = backend.updateEvent(editingEventId, mainId, subId, dateField.text, timeField.text, notesField.text)
                        }
                        if (ok) {
                            setStatus(backend.status)
                            eventDialog.close()
                        } else {
                            setStatus(backend.status)
                        }
                    }
                    ToolTip.visible: hovered
                    ToolTip.text: editingEventId === -1 ? "Add" : "Save"
                }
            }
        }
    }

    // --- Category management dialog ---
    Dialog {
        id: categoryDialog
        title: "Manage categories"
        modal: true
        anchors.centerIn: parent
        width: Math.min(760, window.width - 40)
        height: Math.min(620, window.height - 60)
        padding: 20
        standardButtons: Dialog.NoButton
        Material.roundedScale: Material.MediumScale
        Material.theme: window.Material.theme
        Material.accent: theme.accent
        Material.primary: theme.accent
        Material.background: theme.surfaceBackground
        Material.foreground: theme.textPrimary

        property int manageMainId: 0
        property int manageSubId: 0
        property var manageSubList: []

        function refreshLists() {
            // keep selection if possible
            backend.refreshMainCategories()
            if (manageMainId > 0) {
                backend.refreshSubCategories(manageMainId)
                manageSubList = backend.subCategories
            } else {
                manageSubList = []
            }
            syncMainCombo()
            syncSubCombo()
        }

        function syncMainCombo() {
            var list = backend.mainCategories
            manageMainCombo.currentIndex = -1
            for (var i = 0; i < list.length; i++) {
                if (list[i].id === manageMainId) { manageMainCombo.currentIndex = i; break; }
            }
        }

        function syncSubCombo() {
            manageSubList = backend.subCategories
            manageSubCombo.currentIndex = -1
            for (var i = 0; i < manageSubList.length; i++) {
                if (manageSubList[i].id === manageSubId) { manageSubCombo.currentIndex = i; break; }
            }
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 14

            Label {
                text: "Main categories and sub-categories are stored separately. Editing a name updates all linked events."
                wrapMode: Text.WordWrap
                color: theme.textMuted
                font.pixelSize: 12
                Layout.fillWidth: true
            }

            // Main category section
            GroupBox {
                title: "Main category"
                Layout.fillWidth: true
                padding: 12
                background: Rectangle { color: theme.subSurfaceBackground; radius: 10; border.color: theme.borderColor; y: parent.topPadding - parent.bottomPadding; width: parent.width; height: parent.height - parent.topPadding + parent.bottomPadding }

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        ComboBox {
                            id: manageMainCombo
                            Layout.fillWidth: true
                            textRole: "name"
                            valueRole: "id"
                            model: backend.mainCategories
                            onActivated: {
                                categoryDialog.manageMainId = currentValue || 0
                                categoryDialog.manageSubId = 0
                                backend.refreshSubCategories(categoryDialog.manageMainId)
                                categoryDialog.syncSubCombo()
                                mainNameField.text = currentText || ""
                                subNameField.text = ""
                            }
                        }
                        ToolButton {
                            icon.source: iconUrl("trash")
                            icon.color: theme.dangerColor
                            onClicked: {
                                if (categoryDialog.manageMainId > 0) {
                                    if (backend.deleteMainCategory(categoryDialog.manageMainId)) {
                                        categoryDialog.manageMainId = 0
                                        categoryDialog.manageSubId = 0
                                        mainNameField.text = ""
                                        subNameField.text = ""
                                        categoryDialog.refreshLists()
                                    }
                                    setStatus(backend.status)
                                }
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: "Delete selected main category"
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        TextField {
                            id: mainNameField
                            Layout.fillWidth: true
                            placeholderText: "Main category name"
                        }
                        ToolButton {
                            icon.source: iconUrl("plus")
                            icon.color: theme.accent
                            onClicked: {
                                var id = backend.addMainCategory(mainNameField.text)
                                if (id > 0) {
                                    categoryDialog.manageMainId = id
                                    backend.refreshSubCategories(id)
                                    categoryDialog.refreshLists()
                                    mainNameField.text = window.mainNameByIdFromBackend(id)
                                }
                                setStatus(backend.status)
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: "Add main category"
                        }
                        ToolButton {
                            icon.source: iconUrl("save")
                            icon.color: theme.infoColor
                            onClicked: {
                                if (categoryDialog.manageMainId > 0) {
                                    if (backend.renameMainCategory(categoryDialog.manageMainId, mainNameField.text)) {
                                        categoryDialog.refreshLists()
                                    }
                                    setStatus(backend.status)
                                }
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: "Rename selected main category"
                        }
                    }
                }
            }

            // Sub category section
            GroupBox {
                title: "Sub-category"
                Layout.fillWidth: true
                Layout.fillHeight: true
                padding: 12
                background: Rectangle { color: theme.subSurfaceBackground; radius: 10; border.color: theme.borderColor; y: parent.topPadding - parent.bottomPadding; width: parent.width; height: parent.height - parent.topPadding + parent.bottomPadding }

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    Label {
                        text: categoryDialog.manageMainId > 0 ? "Sub-categories for the selected main category" : "Select a main category first"
                        color: theme.textMuted
                        font.pixelSize: 12
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        ComboBox {
                            id: manageSubCombo
                            Layout.fillWidth: true
                            textRole: "name"
                            valueRole: "id"
                            model: backend.subCategories
                            enabled: categoryDialog.manageMainId > 0
                            onActivated: {
                                categoryDialog.manageSubId = currentValue || 0
                                subNameField.text = currentText || ""
                            }
                        }
                        ToolButton {
                            icon.source: iconUrl("trash")
                            icon.color: theme.dangerColor
                            enabled: categoryDialog.manageSubId > 0
                            onClicked: {
                                if (categoryDialog.manageSubId > 0) {
                                    if (backend.deleteSubCategory(categoryDialog.manageSubId)) {
                                        categoryDialog.manageSubId = 0
                                        subNameField.text = ""
                                        categoryDialog.refreshLists()
                                    }
                                    setStatus(backend.status)
                                }
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: "Delete selected sub-category"
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        TextField {
                            id: subNameField
                            Layout.fillWidth: true
                            placeholderText: "Sub-category name"
                            enabled: categoryDialog.manageMainId > 0
                        }
                        ToolButton {
                            icon.source: iconUrl("plus")
                            icon.color: theme.accent
                            enabled: categoryDialog.manageMainId > 0
                            onClicked: {
                                var id = backend.addSubCategory(categoryDialog.manageMainId, subNameField.text)
                                if (id > 0) {
                                    categoryDialog.manageSubId = id
                                    categoryDialog.refreshLists()
                                    // select it
                                    var list = backend.subCategories
                                    for (var i = 0; i < list.length; i++) {
                                        if (list[i].id === id) { manageSubCombo.currentIndex = i; subNameField.text = list[i].name; break }
                                    }
                                }
                                setStatus(backend.status)
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: "Add sub-category"
                        }
                        ToolButton {
                            icon.source: iconUrl("save")
                            icon.color: theme.infoColor
                            enabled: categoryDialog.manageSubId > 0
                            onClicked: {
                                if (categoryDialog.manageSubId > 0) {
                                    if (backend.renameSubCategory(categoryDialog.manageSubId, subNameField.text)) {
                                        categoryDialog.refreshLists()
                                    }
                                    setStatus(backend.status)
                                }
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: "Rename selected sub-category"
                        }
                    }

                    Item { Layout.fillHeight: true }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                ToolButton {
                    icon.source: iconUrl("x")
                    icon.color: theme.textMuted
                    onClicked: {
                        categoryDialog.close()
                        // refresh form combos/subs in case names changed
                        backend.refreshMainCategories()
                        backend.refreshSubCategories(selectedMainId)
                        backend.refreshEvents()
                    }
                    ToolTip.visible: hovered
                    ToolTip.text: "Close"
                }
            }
        }
    }

    // --- Delete confirmation ---
    Dialog {
        id: confirmDeleteDialog
        property int eventId: -1
        property string eventLabel: ""
        title: "Delete event"
        modal: true
        standardButtons: Dialog.NoButton
        anchors.centerIn: parent
        width: Math.min(420, window.width - 40)
        padding: 20
        Material.theme: window.Material.theme
        Material.accent: theme.accent
        Material.primary: theme.accent
        Material.background: theme.surfaceBackground
        Material.foreground: theme.textPrimary

        ColumnLayout {
            anchors.fill: parent
            spacing: 14
            Label {
                text: "Delete this event?\n\n" + confirmDeleteDialog.eventLabel
                color: theme.textPrimary
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                ToolButton {
                    icon.source: iconUrl("x")
                    icon.color: theme.textMuted
                    onClicked: confirmDeleteDialog.close()
                    ToolTip.visible: hovered
                    ToolTip.text: "Cancel"
                }
                ToolButton {
                    icon.source: iconUrl("trash")
                    icon.color: theme.dangerColor
                    onClicked: {
                        if (confirmDeleteDialog.eventId >= 0) {
                            backend.deleteEvent(confirmDeleteDialog.eventId)
                            setStatus(backend.status)
                        }
                        confirmDeleteDialog.close()
                    }
                    ToolTip.visible: hovered
                    ToolTip.text: "Delete"
                }
            }
        }
    }

    function mainNameByIdFromBackend(id) {
        var list = backend.mainCategories
        for (var i = 0; i < list.length; i++) {
            if (list[i].id === id) return list[i].name
        }
        return ""
    }

    Component.onCompleted: {
        var mains = backend.mainCategories
        if (mains.length > 0) {
            selectedMainId = mains[0].id
        }
        // initial filter combo state
        filterMainCombo.currentIndex = 0
        filterSubCombo.currentIndex = 0
    }
}
