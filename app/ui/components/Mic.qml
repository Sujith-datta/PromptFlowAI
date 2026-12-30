import QtQuick
import QtQuick.Controls
AbstractButton{
    id:mic
    property bool compact:false
    property bool listening:win.s.status==="Listening"
    property bool processing:win.s.busy&&!listening||win.s.status==="Speaking"
    property real peak:win.reduce?0:win.meter
    implicitWidth:compact?34:72;implicitHeight:implicitWidth
    hoverEnabled:true
    activeFocusOnTab:true
    Accessible.name:processing?"Cancel":listening?"Finish recording":"Start listening"
    ToolTip.text:Accessible.name;ToolTip.visible:hovered;ToolTip.delay:500
    property bool holding:false
    onPressAndHold:if(!processing&&!listening){holding=true;win.act("mic")}
    onReleased:if(holding){win.act("finish");Qt.callLater(function(){mic.holding=false})}
    onCanceled:if(holding){holding=false;win.act("cancel")}
    onClicked:if(!holding)win.act(processing?"cancel":listening?"finish":"mic")
    Rectangle{
        anchors.centerIn:parent
        width:parent.width+(mic.compact?4:14)+(mic.listening?mic.peak*(mic.compact?6:24):0)
        height:width;radius:width/2;color:Qt.alpha(win.accent,mic.listening?.22:.08)
        border.color:mic.visualFocus?win.violet:Qt.alpha(win.accent,.18)
        Behavior on width{enabled:!win.reduce;NumberAnimation{duration:100}}
    }
    background:Rectangle{
        radius:width/2;color:mic.listening?win.recording:win.accent
        scale:win.reduce?1:mic.down?.94:mic.hovered?1.04:1
        Behavior on scale{SpringAnimation{spring:4;damping:.36}}
        Behavior on color{enabled:!win.reduce;ColorAnimation{duration:120}}
    }
    contentItem:Glyph{
        name:mic.processing?"close":mic.listening?"stop":"mic"
        icon.width:mic.compact?18:30;icon.color:mic.listening?"#201312":win.onAccent;icon.height:icon.width;tint:mic.listening?"#201312":win.onAccent
    }
}
