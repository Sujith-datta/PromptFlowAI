import QtQuick
Rectangle{
    property alias label:caption.text
    color:win.surface;border.color:win.line;radius:5
    implicitWidth:caption.implicitWidth+14;implicitHeight:23
    T{id:caption;anchors.centerIn:parent;font.pixelSize:11;color:win.muted;font.weight:Font.Medium}
}
