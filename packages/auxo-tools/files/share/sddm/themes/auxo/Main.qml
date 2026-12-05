// The Auxo login screen (SDDM). Plain QtQuick only, so it loads on any SDDM greeter (Qt 6).
// Colours and the wallpaper come from theme.conf.user, which auxo-tweak writes with your accent.
import QtQuick

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#0d0c0f"

    readonly property color accent: config.accent || "#e11d2e"
    readonly property color fg: "#f2f0f4"
    readonly property color muted: "#a49ea9"
    readonly property color field: "#1b1a1f"
    readonly property string font: config.font || "Inter"
    readonly property real dim: Number(config.dim || 0.45)
    readonly property real s: Math.max(0.75, Math.min(height / 1080, width / 1920))   // scale with the screen

    property int userIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    property string userName: userModel.count > 0 ? (userAt(userIndex, "name") || "") : ""
    property bool busy: false
    property string message: ""

    function userAt(i, role) {
        var idx = userModel.index(i, 0)
        var r = role === "name" ? Qt.UserRole + 1 : role === "realName" ? Qt.UserRole + 2 : Qt.UserRole + 4
        return userModel.data(idx, r)
    }
    function sessionName(i) {
        return sessionModel.data(sessionModel.index(i, 0), Qt.UserRole + 4) || ""
    }
    function login() {
        if (busy || userName === "") return
        busy = true
        message = ""
        sddm.login(userName, password.text, sessionIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            root.message = "That password didn't work. Try again."
            password.text = ""
            password.forceActiveFocus()
            shake.start()
        }
        function onLoginSucceeded() { root.message = "" }
    }

    // ── the wallpaper, darkened so the text stays readable ──
    Image {
        anchors.fill: parent
        source: config.background || ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
        smooth: true
    }
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: root.dim }
    Rectangle {   // a soft shade behind the login column
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
        width: parent.width * 0.42
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: "#c00b0a0d" }
            GradientStop { position: 1.0; color: "#000b0a0d" }
        }
    }

    // ── top left: the machine ──
    Row {
        anchors { left: parent.left; top: parent.top; leftMargin: 64 * root.s; topMargin: 48 * root.s }
        spacing: 12 * root.s
        Canvas {   // the Auxo mark: a peak with a summit dot
            width: 26 * root.s; height: 24 * root.s
            anchors.verticalCenter: parent.verticalCenter
            onPaint: {
                var c = getContext("2d"); c.reset()
                c.strokeStyle = root.accent; c.lineWidth = 2.6 * root.s; c.lineJoin = "round"; c.lineCap = "round"
                c.beginPath(); c.moveTo(2 * root.s, height - 2 * root.s); c.lineTo(width / 2, 6 * root.s)
                c.lineTo(width - 2 * root.s, height - 2 * root.s); c.stroke()
                c.fillStyle = root.accent; c.beginPath(); c.arc(width / 2, 2.2 * root.s, 2.2 * root.s, 0, Math.PI * 2); c.fill()
            }
        }
        Text { text: "Auxo"; color: root.fg; font.family: root.font; font.pixelSize: 20 * root.s; font.weight: Font.DemiBold
               anchors.verticalCenter: parent.verticalCenter }
        Text { text: sddm.hostName ? "·  " + sddm.hostName : ""; color: root.muted; font.family: root.font
               font.pixelSize: 16 * root.s; anchors.verticalCenter: parent.verticalCenter }
    }

    // ── the login column ──
    Column {
        id: panel
        anchors { left: parent.left; leftMargin: 64 * root.s; verticalCenter: parent.verticalCenter }
        width: 400 * root.s
        spacing: 0

        Text {
            id: clock
            color: root.fg
            font.family: root.font
            font.pixelSize: 88 * root.s
            font.weight: Font.Light
            text: Qt.formatTime(new Date(), config.clock === "12h" ? "h:mm" : "HH:mm")
        }
        Text {
            color: root.muted
            font.family: root.font
            font.pixelSize: 20 * root.s
            text: Qt.formatDate(new Date(), "dddd, d MMMM")
        }
        Item { width: 1; height: 56 * root.s }

        // who
        Row {
            spacing: 14 * root.s
            Rectangle {
                id: avatar
                width: 52 * root.s; height: width; radius: width / 2
                color: root.field
                border.color: Qt.rgba(1, 1, 1, 0.12)
                clip: true
                Text {
                    anchors.centerIn: parent
                    visible: face.status !== Image.Ready
                    text: root.userName ? root.userName.charAt(0).toUpperCase() : "?"
                    color: root.fg; font.family: root.font; font.pixelSize: 22 * root.s; font.weight: Font.DemiBold
                }
                Image {
                    id: face
                    anchors.fill: parent
                    source: userModel.count > 0 ? (root.userAt(root.userIndex, "icon") || "") : ""
                    fillMode: Image.PreserveAspectCrop
                    visible: status === Image.Ready
                }
            }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2 * root.s
                Text {
                    text: (root.userAt(root.userIndex, "realName") || root.userName) || "No users"
                    color: root.fg; font.family: root.font; font.pixelSize: 20 * root.s; font.weight: Font.DemiBold
                }
                Text {
                    visible: userModel.count > 1
                    text: "Switch user"
                    color: switchArea.containsMouse ? root.fg : root.muted
                    font.family: root.font; font.pixelSize: 14 * root.s
                    MouseArea {
                        id: switchArea
                        anchors.fill: parent; anchors.margins: -4
                        hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: { users.visible = !users.visible; sessions.visible = false }
                    }
                }
            }
        }
        Column {   // the other users
            id: users
            visible: false
            topPadding: 10 * root.s
            spacing: 2 * root.s
            Repeater {
                model: userModel
                delegate: Rectangle {
                    required property int index
                    required property string name
                    required property string realName
                    width: panel.width; height: 36 * root.s; radius: 6 * root.s
                    color: um.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                    Text { anchors { left: parent.left; leftMargin: 12 * root.s; verticalCenter: parent.verticalCenter }
                           text: (realName || name) + (realName ? "  (" + name + ")" : "")
                           color: index === root.userIndex ? root.fg : root.muted
                           font.family: root.font; font.pixelSize: 15 * root.s }
                    MouseArea { id: um; anchors.fill: parent; hoverEnabled: true
                                onClicked: { root.userIndex = index; users.visible = false; password.forceActiveFocus() } }
                }
            }
        }
        Item { width: 1; height: 18 * root.s }

        // the password
        Item {
            id: fieldBox
            width: panel.width; height: 50 * root.s
            Rectangle {
                id: fieldBg
                anchors.fill: parent
                radius: 8 * root.s
                color: root.field
                border.width: password.activeFocus ? 2 : 1
                border.color: password.activeFocus ? root.accent : Qt.rgba(1, 1, 1, 0.14)
            }
            TextInput {
                id: password
                anchors { left: parent.left; right: go.left; leftMargin: 16 * root.s; rightMargin: 8 * root.s
                          verticalCenter: parent.verticalCenter }
                echoMode: TextInput.Password
                passwordCharacter: "•"
                color: root.fg
                selectionColor: root.accent
                font.family: root.font
                font.pixelSize: 18 * root.s
                focus: true
                clip: true
                enabled: !root.busy
                onAccepted: root.login()
                Keys.onEscapePressed: { text = ""; root.message = "" }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    visible: !password.text && !password.preeditText
                    text: root.busy ? "Logging in…" : "Password"
                    color: root.muted; font: password.font
                }
            }
            Rectangle {
                id: go
                anchors { right: parent.right; rightMargin: 6 * root.s; verticalCenter: parent.verticalCenter }
                width: 38 * root.s; height: 38 * root.s; radius: 6 * root.s
                color: goArea.pressed ? Qt.darker(root.accent, 1.2) : root.accent
                opacity: root.busy ? 0.5 : 1
                Canvas {   // an arrow
                    anchors.centerIn: parent
                    width: 16 * root.s; height: 14 * root.s
                    onPaint: {
                        var c = getContext("2d"); c.reset(); c.strokeStyle = "#ffffff"; c.lineWidth = 2.2 * root.s
                        c.lineCap = "round"; c.lineJoin = "round"; c.beginPath()
                        c.moveTo(1, height / 2); c.lineTo(width - 2, height / 2)
                        c.moveTo(width / 2, 1.5); c.lineTo(width - 2, height / 2); c.lineTo(width / 2, height - 1.5)
                        c.stroke()
                    }
                }
                MouseArea { id: goArea; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.login() }
            }
            SequentialAnimation {
                id: shake
                NumberAnimation { target: fieldBox; property: "x"; to: 10; duration: 50 }
                NumberAnimation { target: fieldBox; property: "x"; to: -10; duration: 70 }
                NumberAnimation { target: fieldBox; property: "x"; to: 6; duration: 60 }
                NumberAnimation { target: fieldBox; property: "x"; to: 0; duration: 50 }
            }
        }
        Item {
            width: panel.width; height: 30 * root.s
            Text {
                anchors { left: parent.left; verticalCenter: parent.verticalCenter }
                text: root.message !== "" ? root.message : (keyboard && keyboard.capsLock ? "Caps Lock is on" : "")
                color: root.message !== "" ? "#ff8a8a" : "#ffc15a"
                font.family: root.font; font.pixelSize: 14 * root.s
            }
        }

        // which desktop
        Text {
            text: "Desktop: <b>" + root.sessionName(root.sessionIndex) + "</b>  ▾"
            textFormat: Text.StyledText
            color: sessArea.containsMouse ? root.fg : root.muted
            font.family: root.font; font.pixelSize: 15 * root.s
            visible: sessionModel.count > 0
            MouseArea { id: sessArea; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: { sessions.visible = !sessions.visible; users.visible = false } }
        }
        Column {
            id: sessions
            visible: false
            topPadding: 8 * root.s
            spacing: 2 * root.s
            Repeater {
                model: sessionModel
                delegate: Rectangle {
                    required property int index
                    required property string name
                    width: panel.width; height: 34 * root.s; radius: 6 * root.s
                    color: sm.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                    Rectangle { visible: index === root.sessionIndex; width: 3 * root.s; height: parent.height * 0.5
                                radius: width; color: root.accent
                                anchors { left: parent.left; leftMargin: 2; verticalCenter: parent.verticalCenter } }
                    Text { anchors { left: parent.left; leftMargin: 14 * root.s; verticalCenter: parent.verticalCenter }
                           text: name; color: index === root.sessionIndex ? root.fg : root.muted
                           font.family: root.font; font.pixelSize: 15 * root.s }
                    MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true
                                onClicked: { root.sessionIndex = index; sessions.visible = false; password.forceActiveFocus() } }
                }
            }
        }
    }

    // ── bottom: power ──
    Row {
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: 64 * root.s; bottomMargin: 48 * root.s }
        spacing: 28 * root.s
        Repeater {
            model: [
                { label: "Sleep", ok: sddm.canSuspend, act: "suspend" },
                { label: "Restart", ok: sddm.canReboot, act: "reboot" },
                { label: "Shut down", ok: sddm.canPowerOff, act: "powerOff" }
            ]
            delegate: Text {
                required property var modelData
                visible: modelData.ok
                text: modelData.label
                color: pa.containsMouse ? root.fg : root.muted
                font.family: root.font; font.pixelSize: 15 * root.s
                MouseArea { id: pa; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: { if (modelData.act === "suspend") sddm.suspend()
                                         else if (modelData.act === "reboot") sddm.reboot()
                                         else sddm.powerOff() } }
            }
        }
    }
    Text {   // bottom left: what this is
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: 64 * root.s; bottomMargin: 48 * root.s }
        text: "Auxo GNU/Linux"
        color: Qt.rgba(1, 1, 1, 0.35)
        font.family: root.font; font.pixelSize: 13 * root.s
    }

    Timer { interval: 1000; running: true; repeat: true
            onTriggered: clock.text = Qt.formatTime(new Date(), config.clock === "12h" ? "h:mm" : "HH:mm") }
    Component.onCompleted: password.forceActiveFocus()
}
