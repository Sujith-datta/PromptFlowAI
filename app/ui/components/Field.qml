import QtQuick
import QtQuick.Controls
TextField {
    color:win.ink; placeholderTextColor:win.muted;selectionColor:win.accent
    leftPadding:12;rightPadding:12;implicitHeight:34;font.pixelSize:14;selectByMouse:true
    background:Rectangle {radius:7;color:win.raised;border.color:parent.activeFocus?win.accent:win.line}
}
