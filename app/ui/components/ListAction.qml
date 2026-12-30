import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
AbstractButton{
    id:link
    property string symbol
    property string meta
    property color symbolColor:win.muted
    hoverEnabled:true;activeFocusOnTab:true
    implicitHeight:48;Layout.fillWidth:true
    background:Rectangle{
        color:link.hovered||link.visualFocus?win.hover:"transparent";radius:6
        border.color:link.visualFocus?win.violet:"transparent"
    }
    contentItem:RowLayout{
        spacing:12
        Glyph{Layout.leftMargin:8;name:link.symbol;tint:link.symbolColor}
        T{text:link.text;Layout.fillWidth:true;font.pixelSize:14}
        T{text:link.meta;color:win.muted;font.pixelSize:12}
        Glyph{Layout.rightMargin:8;name:link.hovered?"enter":"right";tint:link.hovered?win.ink:win.dim}
    }
}
