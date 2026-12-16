import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

Dialog {
    modal: true
    anchors.centerIn: parent
    padding: 20
    standardButtons: Dialog.NoButton
    Material.roundedScale: Material.MediumScale
    Material.theme: theme.light ? Material.Light : Material.Dark
    Material.accent: theme.accent
    Material.primary: theme.accent
    Material.background: theme.surfaceBackground
    Material.foreground: theme.textPrimary
    background: Rectangle {
        color: theme.surfaceBackground
        radius: 12
        border.color: theme.borderColor
        border.width: 1
    }

    function iconUrl(name) {
        return "file://" + appDir + "/icons/" + name + ".svg"
    }
}
