import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
Window {
    id:bar
    objectName:"voiceBall"
    visible:false
    color:"transparent"
    flags:Qt.Tool|Qt.FramelessWindowHint|Qt.WindowDoesNotAcceptFocus|(win.cfg.top?Qt.WindowStaysOnTopHint:0)
    property real stretch:listening?108:0
    Behavior on stretch {enabled:!win.reduce;SpringAnimation{spring:5;damping:.57;epsilon:.2}}
    width:52+Math.round(stretch);height:52
    property int anchorX:0
    onWidthChanged:if(placed&&!hit.moving)x=Math.round(anchorX-width/2)
    property bool placed:false
    property bool listening:win.s.status==="Listening"
    property bool processing:win.s.busy&&!listening||win.s.status==="Speaking"
    property bool ready:win.s.status==="Prompt ready"
    property bool failed:win.s.status==="Error"
    property bool success:false
    property bool expanded:false
    property string notice:""
    property real spin:0
    property real level:0
    property color signalColor:failed||listening?win.recording:win.violet
    property string labelText:listening?"Stop and insert":processing?"Cancel":"Start hands-free recording"
    function appear(){
        if(!placed){
            screen=win.screen
            x=screen.virtualX+Math.round((screen.width-width)/2)
            y=screen.virtualY+screen.height-height-72
            for(let display of Qt.application.screens){
                if(win.cfg.ballX!==-1&&win.cfg.ballX>=display.virtualX&&win.cfg.ballY>=display.virtualY&&win.cfg.ballX+width<display.virtualX+display.width&&win.cfg.ballY+height<display.virtualY+display.height){
                    x=win.cfg.ballX;y=win.cfg.ballY
                }
            }
            anchorX=x+26
            placed=true
        }
        show()
    }
    function alert(t){
        if(visible&&!win.active){notice=t;expanded=true;clearNotice.restart()}
    }
    onVisibleChanged:if(!visible)expanded=false
    onProcessingChanged:if(processing){expanded=false;notice=""}
    onListeningChanged:{level=0;if(listening){success=false;notice="";expanded=false}}
    Connections{
        target:api
        function onLevel(v){if(bar.listening)bar.level=Math.min(1,v*1.9)}
        function onChanged(){
            if(win.s.status==="Inserted"&&!bar.success){bar.success=true;bar.expanded=false;resetSuccess.restart()}
            if(win.s.status==="Question"||win.s.status==="Speaking"&&win.s.question)bar.expanded=true
        }
    }
    Timer{id:resetSuccess;interval:1150;onTriggered:bar.success=false}
    Timer{id:clearNotice;interval:4200;onTriggered:{bar.notice="";bar.expanded=false}}
    NumberAnimation on spin{from:0;to:360;duration:1050;loops:Animation.Infinite;running:bar.visible&&bar.processing&&!win.reduce}
    Rectangle{
        visible:bar.stretch>1;anchors.centerIn:parent
        width:34+bar.stretch;height:38;radius:19
        color:Qt.alpha(win.surface,Math.max(.90,win.cfg.opacity/100));border.color:win.line
    }
    Rectangle{
        anchors.verticalCenter:parent.verticalCenter;x:26-width/2
        width:36+(bar.listening&&!win.reduce?bar.level*12:0);height:width;radius:width/2
        border.color:Qt.alpha(bar.signalColor,.65);border.width:1.5;color:Qt.alpha(bar.signalColor,.10)
        visible:bar.listening
        Behavior on width{enabled:!win.reduce;NumberAnimation{duration:70}}
    }
    Rectangle{
        width:32;height:32;radius:16;anchors.verticalCenter:parent.verticalCenter;x:10
        color:bar.listening?win.recording:bar.success?win.accent:Qt.alpha(win.surface,Math.max(.85,win.cfg.opacity/100))
        border.color:bar.listening||bar.failed||bar.ready||hit.containsMouse?bar.signalColor:Qt.alpha(win.ink,.28)
        scale:win.reduce?1:hit.pressed?.94:hit.containsMouse?1.065:1
        Behavior on scale{SpringAnimation{spring:4;damping:.4}}
        Behavior on color{enabled:!win.reduce;ColorAnimation{duration:120}}
        Glyph{
            anchors.centerIn:parent;icon.width:16;icon.height:16
            name:bar.success?"check":bar.listening?"stop":bar.processing?"wave":"mic"
            tint:bar.success?win.onAccent:bar.listening?"#302020":bar.failed?win.recording:bar.ready?win.violet:win.ink
        }
        Canvas{
            width:38;height:38;anchors.centerIn:parent;visible:bar.processing
            rotation:bar.spin
            onVisibleChanged:if(visible)requestPaint()
            onPaint:{let c=getContext("2d");c.reset();c.beginPath();c.arc(19,19,17,0,4.2);c.lineWidth=2;c.lineCap="round";c.strokeStyle=win.violet;c.stroke()}
        }
    }
    MouseArea{
        id:hit
        anchors.fill:parent
        acceptedButtons:Qt.LeftButton|Qt.RightButton
        hoverEnabled:true
        cursorShape:moving?Qt.ClosedHandCursor:Qt.PointingHandCursor
        Accessible.role:Accessible.Button;Accessible.name:bar.labelText
        Accessible.onPressAction:win.act("ball")
        property bool moving:false
        property point origin
        property point initial
        onPressed:function(event){origin=Qt.point(event.x,event.y);initial=Qt.point(bar.x,bar.y);moving=false}
        onPositionChanged:function(event){
            if(!pressed)return
            let dx=event.x-origin.x,dy=event.y-origin.y
            if(!moving&&(Math.abs(dx)>5||Math.abs(dy)>5))moving=true
            if(moving){bar.x+=dx;bar.y+=dy}
        }
        onReleased:function(event){
            if(moving){moving=false;bar.anchorX=bar.x+bar.width/2;win.act("ballPosition",[bar.anchorX-26,bar.y]);return}
            if(event.button===Qt.RightButton){bar.expanded=!bar.expanded;return}
            bar.expanded=false
            if(bar.processing&&win.s.status!=="Speaking"&&win.s.status!=="Preparing microphone")win.act("cancel")
            else win.act("ball")
        }
    }
    Wave{visible:bar.listening&&bar.stretch>96;compact:true;x:51;width:58;height:27;tint:win.recording;anchors.verticalCenter:parent.verticalCenter}
    ActionButton{visible:bar.listening&&bar.stretch>96;x:116;anchors.verticalCenter:parent.verticalCenter;symbol:"close";flatLook:true;hint:"Cancel recording";onClicked:win.act("cancel")}
    Window{
        id:caption
        flags:Qt.Tool|Qt.FramelessWindowHint|Qt.WindowDoesNotAcceptFocus|Qt.WindowStaysOnTopHint
        color:"transparent"
        visible:bar.visible&&bar.expanded
        width:356;height:info.implicitHeight+76
        x:Math.min(bar.screen.virtualX+bar.screen.width-width-8,Math.max(bar.screen.virtualX+8,bar.anchorX-width/2))
        y:bar.y-height<bar.screen.virtualY?bar.y+52:bar.y-height
        Box{
            anchors.fill:parent;anchors.margins:4;radius:12
            ColumnLayout{
                anchors.fill:parent;anchors.margins:12;spacing:8
                T{id:info;Layout.fillWidth:true;wrapMode:Text.Wrap;maximumLineCount:3;text:bar.notice||win.s.error||win.s.question||(bar.ready?win.s.prompt:bar.labelText)}
                RowLayout{
                    ActionButton{symbol:"compose";hint:"Review in PromptFlow";flatLook:true;onClicked:{bar.expanded=false;win.go(0)}}
                    Item{Layout.fillWidth:true}
                    ActionButton{text:"Settings";visible:bar.failed&&!win.s.retryText;onClicked:win.go(4)}
                    ActionButton{text:"Retry";visible:bar.failed;onClicked:win.act(win.s.retryText?"retry":"ball")}
                    ActionButton{text:"Generate";visible:!!win.s.question||!!win.s.retryText;onClicked:win.act("generate")}
                    ActionButton{text:"Copy";visible:bar.ready;onClicked:win.act("copy")}
                    ActionButton{text:"Paste last";primary:true;visible:!!win.s.prompt&&!bar.processing&&!bar.listening;onClicked:{bar.expanded=false;win.act("pasteLast")}}
                    ActionButton{symbol:"close";hint:"Dismiss";flatLook:true;onClicked:bar.expanded=false}
                }
            }
        }
    }
}
