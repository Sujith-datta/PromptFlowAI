import QtQuick
import QtQuick.Controls.impl
IconLabel {
    property string name
    property color tint: win.muted
    icon.source: name ? "../../../assets/icons/"+name+".svg" : ""
    icon.color: tint
    icon.width: 19; icon.height: 19
    implicitWidth: 20;implicitHeight: 20
}

