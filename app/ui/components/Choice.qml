import QtQuick
import QtQuick.Controls
ComboBox {
    id:c
    padding:0
    property string field
    property var value:field?win.cfg[field]:""
    property string emptyLabel:"Default voice"
    currentIndex: model?Math.max(0,model.indexOf(value)):0
    implicitWidth:178;implicitHeight:32
    onActivated: if(field) api.setting(field,model[index])
    contentItem: T {leftPadding:12;rightPadding:24;font.pixelSize:13;text:c.displayText||c.emptyLabel}
    background: Rectangle {radius:7;color:win.raised;border.color:c.activeFocus?win.accent:win.line}
    indicator: Glyph {anchors.right:parent.right;anchors.rightMargin:9;anchors.verticalCenter:parent.verticalCenter;name:"down"}
    delegate: ItemDelegate {
        required property var modelData
        width:c.width
        contentItem:T {text:String(modelData)||c.emptyLabel;font.pixelSize:13}
        background:Rectangle {color:parent.hovered?win.hover:win.raised}
    }
    popup.background: Rectangle {radius:9;color:win.raised;border.color:win.line}
}
