import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Button {
    id:b
    property bool primary:false
    property bool flatLook:false
    property bool selected:false
    property bool startAligned:false
    property string symbol
    property string hint
    property color tone:primary?win.onAccent:selected||hovered?win.ink:flatLook?win.muted:win.ink
    property color iconTone:tone
    property int typeSize:13
    implicitHeight:32
    implicitWidth:Math.max(32,layout.implicitWidth+(text?24:8))
    hoverEnabled:true
    activeFocusOnTab:true
    focusPolicy:Qt.StrongFocus
    Accessible.name:text||hint
    ToolTip.text:hint
    ToolTip.visible:hovered&&!!hint
    ToolTip.delay:550
    opacity:enabled?1:.49
    background:Rectangle{
        radius:7
        color:b.primary?(b.down?Qt.darker(win.accent,1.15):b.hovered?Qt.lighter(win.accent,1.07):win.accent):b.down||b.selected?win.selected:b.hovered?win.hover:b.flatLook?"transparent":win.raised
        border.color:b.visualFocus?win.violet:b.flatLook||b.primary?"transparent":win.line
        border.width:b.visualFocus?2:1
        Behavior on color{enabled:!win.reduce;ColorAnimation{duration:110}}
    }
    contentItem:Item{
        RowLayout{
            id:layout;spacing:8
            anchors.verticalCenter:parent.verticalCenter
            x:b.startAligned?6:Math.round((parent.width-width)/2)
            Glyph{visible:!!b.symbol;name:b.symbol;tint:b.iconTone;Layout.preferredWidth:18;Layout.preferredHeight:18}
            T{visible:!!b.text;text:b.text;color:b.tone;font.weight:b.selected||b.primary?Font.DemiBold:Font.Medium;font.pixelSize:b.typeSize}
        }
    }
    scale:down&&!win.reduce?.98:1
    Behavior on scale{enabled:!win.reduce;NumberAnimation{duration:90}}
}
