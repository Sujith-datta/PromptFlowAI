import QtQuick
Item{
    id:wave
    property bool compact:false
    property bool active:win.s.status==="Listening"
    property bool waiting:win.s.busy&&!active||win.s.status==="Speaking"
    property int bars:compact?19:93
    property real phase:0
    property var trace:[]
    property real gap:compact?0:100
    property color tint:win.violet
    NumberAnimation on phase{
        running:wave.visible&&wave.waiting&&!win.reduce;from:0;to:6.283;duration:1350;loops:Animation.Infinite
    }
    Connections{
        target:api
        enabled:wave.visible&&wave.active
        function onLevel(v){wave.trace=[Math.min(1,v*1.8),...wave.trace.slice(0,48)]}
    }
    onActiveChanged:trace=[]
    Repeater{
        model:wave.bars
        Rectangle{
            required property int index
            readonly property real pos:index/(wave.bars-1)
            readonly property real u:Math.abs(pos-.5)*2
            readonly property real e:Math.pow(Math.max(0,1-u),.72)
            readonly property real sample:wave.trace[Math.round(u*(wave.bars-1)/2)]||0
            readonly property real profileHeight:wave.compact?.15+.26*Math.pow(Math.sin(index*.91),2):.11+.60*Math.pow(Math.sin(index*.74+.8),2)*(.7+.3*Math.sin(index*.36))+.21*Math.cos(index*.41)
            readonly property real move:wave.waiting?.28+.32*Math.cos(wave.phase-index*.34):Math.max(.05,profileHeight)
            width:wave.compact?2.5:Math.max(2,Math.min(4,(wave.width-wave.gap)/wave.bars*.58))
            x:Math.round(pos*(wave.width-width-wave.gap)+(pos>.5?wave.gap:0))
            visible:wave.compact||pos!==.5
            height:Math.max(width,Math.round(wave.height*e*(wave.active?.12+.88*sample:move)))
            radius:width/2
            anchors.verticalCenter:parent.verticalCenter
            color:wave.tint
            opacity:(wave.active?.58:.24)+e*(wave.active?.42:.64)
            Behavior on height{enabled:!win.reduce&&wave.active;NumberAnimation{duration:55}}
        }
    }
}
