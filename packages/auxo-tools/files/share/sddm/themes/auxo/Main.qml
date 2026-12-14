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
    // the desktop style (auxo-tweak writes it with the style you picked): auxo, windows, mac or retro
    readonly property string style: ["windows", "mac", "retro"].indexOf(config.style) >= 0 ? config.style : "auxo"
    property int failures: 0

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
    function login(text) {
        if (busy || userName === "") return
        busy = true
        message = ""
        sddm.login(userName, text, sessionIndex)
    }
    function pwField() {
        return style === "windows" ? winPw : style === "mac" ? macPw : style === "retro" ? retroPw : password
    }
    function hhmm() {   // Windows and the Mac write 1:10, not 01:10
        return Qt.formatTime(new Date(), config.clock === "12h" || style === "mac" ? "h:mm" : style === "windows" ? "H:mm" : "HH:mm")
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            root.message = root.style === "windows" ? "The password is incorrect. Try again."
                         : root.style === "retro" ? "The password you typed is incorrect." : "That password didn't work. Try again."
            root.pwField().text = ""
            root.pwField().forceActiveFocus()
            root.failures++
            if (root.style === "auxo") shake.start()
            if (root.style === "mac") macShake.start()
        }
        function onLoginSucceeded() { root.message = "" }
    }

    // ── the wallpaper, darkened so the text stays readable ──
    Image {
        anchors.fill: parent
        visible: root.style === "auxo" || root.style === "mac"
        source: config.background || ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
        smooth: true
    }
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: root.style === "mac" ? 0.08 : root.dim
                visible: root.style === "auxo" || root.style === "mac" }
    Rectangle {   // a soft shade behind the login column
        visible: root.style === "auxo"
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
        visible: root.style === "auxo"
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
        visible: root.style === "auxo"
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
                onAccepted: root.login(password.text)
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
                MouseArea { id: goArea; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.login(password.text) }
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
        visible: root.style === "auxo"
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
        visible: root.style === "auxo"
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: 64 * root.s; bottomMargin: 48 * root.s }
        text: "Auxo GNU/Linux"
        color: Qt.rgba(1, 1, 1, 0.35)
        font.family: root.font; font.pixelSize: 13 * root.s
    }

    // ═══ the Windows style: Windows 11's sign-in screen ═══
    Item {
        id: winView
        anchors.fill: parent
        visible: root.style === "windows"
        Image {   // the wallpaper, frosted: drawn tiny and stretched (no effects module needed)
            anchors.fill: parent
            source: config.background || ""
            sourceSize.width: 160
            fillMode: Image.PreserveAspectCrop
            smooth: true
        }
        Rectangle { anchors.fill: parent; color: "#000000"; opacity: 0.38 }
        Column {
            anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 96 * root.s }
            Text { id: winClock; anchors.horizontalCenter: parent.horizontalCenter; text: root.hhmm()
                   color: "#ffffff"; font.family: root.font; font.pixelSize: 120 * root.s; font.weight: Font.DemiBold }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatDate(new Date(), "dddd, MMMM d")
                   color: "#ffffff"; opacity: 0.9; font.family: root.font; font.pixelSize: 24 * root.s }
        }
        Column {
            id: winCol
            anchors { horizontalCenter: parent.horizontalCenter; verticalCenter: parent.verticalCenter; verticalCenterOffset: 90 * root.s }
            spacing: 18 * root.s
            Rectangle {   // your picture, big and round
                anchors.horizontalCenter: parent.horizontalCenter
                width: 192 * root.s; height: width; radius: width / 2
                color: Qt.rgba(1, 1, 1, 0.16); clip: true
                Canvas {   // a person, when there's no picture
                    anchors.fill: parent; visible: winFace.status !== Image.Ready
                    onPaint: { var c = getContext("2d"); c.reset(); c.fillStyle = "rgba(255,255,255,0.85)"
                               c.beginPath(); c.arc(width / 2, height * 0.38, width * 0.17, 0, Math.PI * 2); c.fill()
                               c.beginPath(); c.arc(width / 2, height * 0.98, width * 0.33, Math.PI, 0); c.fill() }
                }
                Image { id: winFace; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; visible: status === Image.Ready
                        source: userModel.count > 0 ? (root.userAt(root.userIndex, "icon") || "") : "" }
            }
            Text { anchors.horizontalCenter: parent.horizontalCenter
                   text: (root.userAt(root.userIndex, "realName") || root.userName) || "No users"
                   color: "#ffffff"; font.family: root.font; font.pixelSize: 30 * root.s; font.weight: Font.DemiBold }
            Rectangle {   // the password box: square-ish, the accent underneath when you type
                id: winBox
                anchors.horizontalCenter: parent.horizontalCenter
                width: 296 * root.s; height: 38 * root.s; radius: 4 * root.s
                color: Qt.rgba(0.11, 0.11, 0.11, 0.72)
                border.color: Qt.rgba(1, 1, 1, 0.2); border.width: 1
                Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
                            height: 2; radius: 1; color: winPw.activeFocus ? root.accent : Qt.rgba(1, 1, 1, 0.45) }
                TextInput {
                    id: winPw
                    anchors { left: parent.left; right: winGo.left; leftMargin: 12 * root.s; rightMargin: 6 * root.s
                              verticalCenter: parent.verticalCenter }
                    echoMode: TextInput.Password; passwordCharacter: "●"
                    color: "#ffffff"; selectionColor: root.accent
                    font.family: root.font; font.pixelSize: 15 * root.s
                    clip: true; enabled: !root.busy
                    onAccepted: root.login(text)
                    Text { anchors.verticalCenter: parent.verticalCenter; visible: !winPw.text && !winPw.preeditText
                           text: root.busy ? "Welcome" : "Password"; color: Qt.rgba(1, 1, 1, 0.66); font: winPw.font }
                }
                Rectangle {
                    id: winGo
                    anchors { right: parent.right; rightMargin: 4 * root.s; verticalCenter: parent.verticalCenter }
                    width: 30 * root.s; height: 30 * root.s; radius: 4 * root.s
                    color: wga.containsMouse ? Qt.rgba(1, 1, 1, 0.12) : "transparent"
                    Canvas { anchors.centerIn: parent; width: 14 * root.s; height: 12 * root.s
                             onPaint: { var c = getContext("2d"); c.reset(); c.strokeStyle = "#ffffff"; c.lineWidth = 1.8 * root.s
                                        c.lineCap = "round"; c.lineJoin = "round"; c.beginPath()
                                        c.moveTo(1, height / 2); c.lineTo(width - 1, height / 2)
                                        c.moveTo(width / 2, 1); c.lineTo(width - 1, height / 2); c.lineTo(width / 2, height - 1)
                                        c.stroke() } }
                    MouseArea { id: wga; anchors.fill: parent; hoverEnabled: true; onClicked: root.login(winPw.text) }
                }
            }
            Text { anchors.horizontalCenter: parent.horizontalCenter; visible: text !== ""
                   text: root.message !== "" ? root.message : (keyboard && keyboard.capsLock ? "Caps Lock is on" : "")
                   color: "#ffffff"; font.family: root.font; font.pixelSize: 14 * root.s }
            Text { anchors.horizontalCenter: parent.horizontalCenter; visible: sessionModel.count > 1
                   text: "Sign in to " + root.sessionName(root.sessionIndex) + "  ▾"; color: Qt.rgba(1, 1, 1, 0.75)
                   font.family: root.font; font.pixelSize: 13 * root.s
                   MouseArea { anchors.fill: parent; anchors.margins: -6
                               onClicked: root.sessionIndex = (root.sessionIndex + 1) % sessionModel.count } }
        }
        Column {   // other people on this PC, bottom left
            anchors { left: parent.left; bottom: parent.bottom; leftMargin: 28 * root.s; bottomMargin: 28 * root.s }
            spacing: 4 * root.s
            visible: userModel.count > 1
            Repeater {
                model: userModel
                delegate: Rectangle {
                    required property int index
                    required property string name
                    required property string realName
                    width: 240 * root.s; height: 52 * root.s; radius: 4 * root.s
                    color: index === root.userIndex ? Qt.rgba(1, 1, 1, 0.14) : (wu.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent")
                    Row { anchors { left: parent.left; leftMargin: 10 * root.s; verticalCenter: parent.verticalCenter }
                          spacing: 12 * root.s
                          Rectangle { width: 36 * root.s; height: width; radius: width / 2; color: Qt.rgba(1, 1, 1, 0.2)
                                      Text { anchors.centerIn: parent; text: (realName || name).charAt(0).toUpperCase()
                                             color: "#ffffff"; font.family: root.font; font.pixelSize: 16 * root.s } }
                          Text { anchors.verticalCenter: parent.verticalCenter; text: realName || name; color: "#ffffff"
                                 font.family: root.font; font.pixelSize: 15 * root.s } }
                    MouseArea { id: wu; anchors.fill: parent; hoverEnabled: true
                                onClicked: { root.userIndex = index; winPw.forceActiveFocus() } }
                }
            }
        }
        Row {   // bottom right: power
            anchors { right: parent.right; bottom: parent.bottom; rightMargin: 28 * root.s; bottomMargin: 24 * root.s }
            spacing: 10 * root.s
            Rectangle {
                width: 40 * root.s; height: width; radius: 4 * root.s
                color: wpa.containsMouse || winPower.visible ? Qt.rgba(1, 1, 1, 0.12) : "transparent"
                Canvas { anchors.centerIn: parent; width: 20 * root.s; height: width
                         onPaint: { var c = getContext("2d"); c.reset(); c.strokeStyle = "#ffffff"; c.lineWidth = 1.8 * root.s
                                    c.lineCap = "round"; c.beginPath(); c.arc(width / 2, height / 2 + 1, width * 0.4, -Math.PI * 0.32, Math.PI * 1.32)
                                    c.stroke(); c.beginPath(); c.moveTo(width / 2, 1); c.lineTo(width / 2, height / 2); c.stroke() } }
                MouseArea { id: wpa; anchors.fill: parent; hoverEnabled: true; onClicked: winPower.visible = !winPower.visible }
            }
        }
        Rectangle {   // the power flyout
            id: winPower
            visible: false
            anchors { right: parent.right; bottom: parent.bottom; rightMargin: 28 * root.s; bottomMargin: 72 * root.s }
            width: 180 * root.s; height: winPowerCol.height + 8 * root.s; radius: 8 * root.s
            color: "#f02c2c2c"; border.color: Qt.rgba(1, 1, 1, 0.08)
            Column {
                id: winPowerCol
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 4 * root.s }
                Repeater {
                    model: [{ label: "Sleep", ok: sddm.canSuspend, act: "suspend" }, { label: "Shut down", ok: sddm.canPowerOff, act: "powerOff" },
                            { label: "Restart", ok: sddm.canReboot, act: "reboot" }]
                    delegate: Rectangle {
                        required property var modelData
                        visible: modelData.ok
                        width: parent.width; height: 36 * root.s; radius: 4 * root.s
                        color: wpm.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                        Text { anchors { left: parent.left; leftMargin: 12 * root.s; verticalCenter: parent.verticalCenter }
                               text: modelData.label; color: "#ffffff"; font.family: root.font; font.pixelSize: 14 * root.s }
                        MouseArea { id: wpm; anchors.fill: parent; hoverEnabled: true
                                    onClicked: modelData.act === "suspend" ? sddm.suspend() : modelData.act === "reboot" ? sddm.reboot() : sddm.powerOff() }
                    }
                }
            }
        }
    }

    // ═══ the Mac style: macOS's login window ═══
    Item {
        id: macView
        anchors.fill: parent
        visible: root.style === "mac"
        Column {
            anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 70 * root.s }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatDate(new Date(), "dddd d MMMM")
                   color: "#ffffff"; opacity: 0.85; font.family: root.font; font.pixelSize: 26 * root.s; font.weight: Font.DemiBold }
            Text { id: macClock; anchors.horizontalCenter: parent.horizontalCenter; text: root.hhmm()
                   color: "#ffffff"; opacity: 0.85; font.family: root.font; font.pixelSize: 180 * root.s; font.weight: Font.Bold }
        }
        Column {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 150 * root.s }
            spacing: 10 * root.s
            Row {   // everyone on this Mac… PC: you, bigger
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 26 * root.s
                Repeater {
                    model: userModel
                    delegate: Rectangle {
                        required property int index
                        required property string name
                        required property string realName
                        required property string icon
                        visible: index === root.userIndex || userModel.count > 1
                        width: (index === root.userIndex ? 72 : 54) * root.s; height: width; radius: width / 2
                        anchors.verticalCenter: parent.verticalCenter
                        color: Qt.rgba(1, 1, 1, 0.25); clip: true
                        opacity: index === root.userIndex ? 1 : 0.7
                        Text { anchors.centerIn: parent; visible: mf.status !== Image.Ready
                               text: (realName || name).charAt(0).toUpperCase(); color: "#ffffff"
                               font.family: root.font; font.pixelSize: parent.width * 0.42; font.weight: Font.DemiBold }
                        Image { id: mf; anchors.fill: parent; source: icon || ""; fillMode: Image.PreserveAspectCrop
                                visible: status === Image.Ready }
                        MouseArea { anchors.fill: parent; onClicked: { root.userIndex = index; macPw.forceActiveFocus() } }
                    }
                }
            }
            Text { anchors.horizontalCenter: parent.horizontalCenter
                   text: (root.userAt(root.userIndex, "realName") || root.userName) || "No users"
                   color: "#ffffff"; font.family: root.font; font.pixelSize: 17 * root.s; font.weight: Font.DemiBold }
            Rectangle {   // the glass pill
                id: macPill
                property real shakeX: 0
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.horizontalCenterOffset: shakeX
                width: 220 * root.s; height: 34 * root.s; radius: height / 2
                color: Qt.rgba(1, 1, 1, 0.22); border.color: Qt.rgba(1, 1, 1, 0.25); border.width: 1
                TextInput {
                    id: macPw
                    anchors { left: parent.left; right: macGo.left; leftMargin: 14 * root.s; rightMargin: 4 * root.s
                              verticalCenter: parent.verticalCenter }
                    horizontalAlignment: TextInput.AlignHCenter
                    echoMode: TextInput.Password; passwordCharacter: "●"
                    color: "#ffffff"; selectionColor: root.accent
                    font.family: root.font; font.pixelSize: 14 * root.s
                    clip: true; enabled: !root.busy
                    onAccepted: root.login(text)
                    Text { anchors.centerIn: parent; visible: !macPw.text && !macPw.preeditText
                           text: "Enter Password"; color: Qt.rgba(1, 1, 1, 0.7); font: macPw.font }
                }
                Rectangle {
                    id: macGo
                    anchors { right: parent.right; rightMargin: 4 * root.s; verticalCenter: parent.verticalCenter }
                    width: 26 * root.s; height: width; radius: width / 2
                    visible: macPw.text.length > 0
                    color: Qt.rgba(1, 1, 1, 0.3)
                    Text { anchors.centerIn: parent; text: "→"; color: "#ffffff"; font.pixelSize: 15 * root.s }
                    MouseArea { anchors.fill: parent; onClicked: root.login(macPw.text) }
                }
                SequentialAnimation {
                    id: macShake
                    NumberAnimation { target: macPill; property: "shakeX"; to: 12; duration: 50 }
                    NumberAnimation { target: macPill; property: "shakeX"; to: -12; duration: 70 }
                    NumberAnimation { target: macPill; property: "shakeX"; to: 8; duration: 60 }
                    NumberAnimation { target: macPill; property: "shakeX"; to: 0; duration: 50 }
                }
            }
            Text { anchors.horizontalCenter: parent.horizontalCenter
                   text: root.message !== "" ? root.message : (sessionModel.count > 1 ? root.sessionName(root.sessionIndex) + "  ▾" : "")
                   color: Qt.rgba(1, 1, 1, 0.7); font.family: root.font; font.pixelSize: 12 * root.s
                   MouseArea { anchors.fill: parent; anchors.margins: -6
                               onClicked: if (sessionModel.count > 1) root.sessionIndex = (root.sessionIndex + 1) % sessionModel.count } }
        }
        Row {   // Sleep, Restart, Shut Down: round buttons, like the Mac's
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 36 * root.s }
            spacing: 44 * root.s
            Repeater {
                model: [{ label: "Sleep", ok: sddm.canSuspend, act: "suspend" }, { label: "Restart", ok: sddm.canReboot, act: "reboot" },
                        { label: "Shut Down", ok: sddm.canPowerOff, act: "powerOff" }]
                delegate: Column {
                    required property var modelData
                    visible: modelData.ok
                    spacing: 6 * root.s
                    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 40 * root.s; height: width; radius: width / 2
                                color: mpa.containsMouse ? Qt.rgba(1, 1, 1, 0.35) : Qt.rgba(1, 1, 1, 0.2)
                                Canvas { anchors.centerIn: parent; width: 16 * root.s; height: width
                                         onPaint: { var c = getContext("2d"); c.reset(); c.strokeStyle = "#ffffff"; c.lineWidth = 1.8 * root.s
                                                    c.lineCap = "round"; c.beginPath(); c.arc(width / 2, height / 2 + 1, width * 0.4, -Math.PI * 0.3, Math.PI * 1.3)
                                                    c.stroke(); c.beginPath(); c.moveTo(width / 2, 0); c.lineTo(width / 2, height / 2); c.stroke() } }
                                MouseArea { id: mpa; anchors.fill: parent; hoverEnabled: true
                                            onClicked: modelData.act === "suspend" ? sddm.suspend() : modelData.act === "reboot" ? sddm.reboot() : sddm.powerOff() } }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.label; color: "#ffffff"; opacity: 0.85
                           font.family: root.font; font.pixelSize: 12 * root.s }
                }
            }
        }
    }

    // ═══ the Retro style: Windows 98's log-on box ═══
    Rectangle {
        id: retroView
        anchors.fill: parent
        visible: root.style === "retro"
        color: "#008080"
        readonly property string pix: "Pixelify Sans"
        component Bevel: Rectangle {   // a raised (or, sunk, pressed-in) Windows 98 edge
            property bool sunk: false
            color: "#c0c0c0"
            Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: 2; color: parent.sunk ? "#808080" : "#ffffff" }
            Rectangle { anchors { left: parent.left; top: parent.top; bottom: parent.bottom } width: 2; color: parent.sunk ? "#808080" : "#ffffff" }
            Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 2; color: parent.sunk ? "#ffffff" : "#404040" }
            Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 2; color: parent.sunk ? "#ffffff" : "#404040" }
        }
        component Btn: Bevel {
            id: btn
            property string label
            signal clicked()
            width: 92 * root.s; height: 28 * root.s
            sunk: ba.pressed
            Text { anchors.centerIn: parent; text: btn.label; color: "#000000"; font.family: retroView.pix; font.pixelSize: 13 * root.s }
            MouseArea { id: ba; anchors.fill: parent; onClicked: btn.clicked() }
        }
        Bevel {
            id: dlg
            anchors.centerIn: parent
            width: 540 * root.s; height: 204 * root.s
            Rectangle {   // the title bar
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 4 * root.s }
                height: 22 * root.s
                gradient: Gradient { orientation: Gradient.Horizontal
                                     GradientStop { position: 0; color: "#000080" } GradientStop { position: 1; color: "#1084d0" } }
                Text { anchors { left: parent.left; leftMargin: 6 * root.s; verticalCenter: parent.verticalCenter }
                       text: "Welcome to Auxo"; color: "#ffffff"; font.family: retroView.pix; font.pixelSize: 13 * root.s; font.bold: true }
            }
            Canvas {   // a key
                x: 20 * root.s; y: 46 * root.s; width: 40 * root.s; height: 40 * root.s
                onPaint: { var c = getContext("2d"); c.reset(); c.fillStyle = "#e8c100"; c.strokeStyle = "#000000"; c.lineWidth = 1.5
                           c.beginPath(); c.arc(width * 0.3, height * 0.32, width * 0.2, 0, Math.PI * 2); c.fill(); c.stroke()
                           c.fillRect(width * 0.42, height * 0.27, width * 0.5, height * 0.11); c.strokeRect(width * 0.42, height * 0.27, width * 0.5, height * 0.11)
                           c.fillRect(width * 0.75, height * 0.38, width * 0.08, height * 0.14); c.fillRect(width * 0.6, height * 0.38, width * 0.08, height * 0.1) }
            }
            Column {
                x: 76 * root.s; y: 44 * root.s
                spacing: 10 * root.s
                Text { text: "Type a user name and password to log on to Auxo."; color: "#000000"
                       width: 320 * root.s; wrapMode: Text.WordWrap
                       font.family: retroView.pix; font.pixelSize: 13 * root.s }
                Grid {
                    columns: 2; rowSpacing: 8 * root.s; columnSpacing: 10 * root.s
                    verticalItemAlignment: Grid.AlignVCenter
                    Text { text: "User name:"; color: "#000000"; font.family: retroView.pix; font.pixelSize: 13 * root.s }
                    Bevel { sunk: true; color: "#ffffff"; width: 230 * root.s; height: 24 * root.s
                            Text { anchors { left: parent.left; leftMargin: 6 * root.s; verticalCenter: parent.verticalCenter }
                                   text: root.userName; color: "#000000"; font.family: retroView.pix; font.pixelSize: 13 * root.s }
                            MouseArea { anchors.fill: parent; onClicked: if (userModel.count > 1) root.userIndex = (root.userIndex + 1) % userModel.count } }
                    Text { text: "Password:"; color: "#000000"; font.family: retroView.pix; font.pixelSize: 13 * root.s }
                    Bevel { sunk: true; color: "#ffffff"; width: 230 * root.s; height: 24 * root.s
                            TextInput { id: retroPw
                                        anchors { fill: parent; leftMargin: 6 * root.s; rightMargin: 4 * root.s }
                                        verticalAlignment: TextInput.AlignVCenter
                                        echoMode: TextInput.Password; passwordCharacter: "*"
                                        color: "#000000"; selectionColor: "#000080"; selectedTextColor: "#ffffff"
                                        font.family: retroView.pix; font.pixelSize: 13 * root.s; clip: true; enabled: !root.busy
                                        onAccepted: root.login(text) } }
                    Text { text: "Desktop:"; color: "#000000"; font.family: retroView.pix; font.pixelSize: 13 * root.s }
                    Bevel { sunk: true; color: "#ffffff"; width: 230 * root.s; height: 24 * root.s
                            Text { anchors { left: parent.left; leftMargin: 6 * root.s; verticalCenter: parent.verticalCenter }
                                   text: root.sessionName(root.sessionIndex) + "  ▾"; color: "#000000"
                                   font.family: retroView.pix; font.pixelSize: 13 * root.s }
                            MouseArea { anchors.fill: parent; onClicked: if (sessionModel.count > 1) root.sessionIndex = (root.sessionIndex + 1) % sessionModel.count } }
                }
                Text { text: root.message; visible: root.message !== ""; color: "#800000"; font.family: retroView.pix; font.pixelSize: 12 * root.s }
            }
            Column {
                anchors { right: parent.right; top: parent.top; rightMargin: 14 * root.s; topMargin: 44 * root.s }
                spacing: 8 * root.s
                Btn { label: "OK"; onClicked: root.login(retroPw.text) }
                Btn { label: "Cancel"; onClicked: { retroPw.text = ""; root.message = "" } }
                Btn { label: "Shut Down..."; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
            }
        }
        Bevel {   // the taskbar's clock corner
            anchors { right: parent.right; bottom: parent.bottom; margins: 4 * root.s }
            sunk: true; width: 96 * root.s; height: 26 * root.s
            Text { id: retroClock; anchors.centerIn: parent; text: Qt.formatTime(new Date(), "h:mm AP"); color: "#000000"
                   font.family: retroView.pix; font.pixelSize: 13 * root.s }
        }
    }

    Timer { interval: 1000; running: true; repeat: true
            onTriggered: { clock.text = Qt.formatTime(new Date(), config.clock === "12h" ? "h:mm" : "HH:mm")
                           winClock.text = root.hhmm(); macClock.text = root.hhmm(); retroClock.text = Qt.formatTime(new Date(), "h:mm AP") } }
    Component.onCompleted: root.pwField().forceActiveFocus()
}
