import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick3D
import QtQuick3D.Helpers

// Auxo Setup: full screen, on its own (no desktop), Axo in 3D on the left, one step at a time on the right.
Item {
    id: app
    width: 1920; height: 1080
    readonly property real u: Math.min(width / 1920, height / 1080)       // one design pixel
    readonly property color accent: setup.accentHex
    readonly property color accent2: setup.accentHex2
    readonly property color bg: "#0a0708"
    readonly property color ink: "#f4eeee"
    readonly property color dim: "#a59a9d"
    readonly property color line: "#2a2124"
    readonly property var steps: ["hello", "region", "disk", "look", "you", "extras", "review"]
    readonly property var stepNames: ["Welcome", "Region", "Drive", "Look", "You", "Extras", "Review"]
    property string page: "hello"
    property real demoProgress: -1
    readonly property int index: steps.indexOf(page)
    property string error: ""
    property string password2: setup.demo ? "correct horse 42!" : ""
    property bool chessMode: false          // playing chess with Axo while it installs

    readonly property string axoMood: chessMode ? setup.chessMood : ({ hello: "wave", region: "idle", disk: "think", look: "happy", you: "point",
                                         extras: "excited", review: "point", installing: "work", done: "celebrate" })[page] || "idle"
    readonly property string axoSays: {
        if (chessMode) return setup.chessSays
        const c = setup.config
        switch (page) {
        case "hello": return "Hi! I'm Axo. Let's get Auxo on this computer. It takes about five minutes."
        case "region": return "Pick your keyboard and where you are, so the clock is right."
        case "disk": return "Where should Auxo live? I'll only touch the drive you pick."
        case "look": return "Ooh, the fun part. Pick a style and a colour. Even I change colour!"
        case "you": return c.fullname ? "Nice to meet you, " + c.fullname.split(" ")[0] + "!" : "What should I call you?"
        case "extras": return "Want any of these? You can always add more later."
        case "review": return "All set. Check it over, then press Install."
        case "installing": return "Installing… I'm on it. Grab a snack."
        case "done": return "Done! Auxo is installed. Take the USB out and restart."
        }
        return ""
    }

    function go(p) { app.error = ""; app.page = p }
    function next() {
        const msg = setup.check(page, app.password2)
        if (msg) { app.error = msg; return }
        if (index >= 0 && index < steps.length - 1) go(steps[index + 1])
    }
    function back() { if (index > 0) go(steps[index - 1]) }

    Rectangle { anchors.fill: parent; color: app.bg }

    // ── the stage: Axo, red light columns melting into the dark ─────────────────────────────────────────
    View3D {
        id: stage
        anchors.fill: parent
        environment: ExtendedSceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: app.bg
            // `lite`: no real GPU (drawn in software): the plain scene, so it stays smooth
            antialiasingMode: lite ? SceneEnvironment.NoAA : SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
            tonemapMode: SceneEnvironment.TonemapModeAces
            exposure: 1.0
            glowEnabled: !lite
            glowStrength: 1.1
            glowIntensity: 0.9
            glowBloom: 0.35
            glowHDRMinimumValue: 1.0
            glowQualityHigh: true
            depthOfFieldEnabled: !lite
            depthOfFieldFocusDistance: 1650
            depthOfFieldFocusRange: 700
            depthOfFieldBlurAmount: 7
            fog: Fog { enabled: true; color: app.bg; depthEnabled: true; depthNear: 1400; depthFar: 5200; depthCurve: 1.2 }
        }
        PerspectiveCamera { id: cam; position: Qt.vector3d(-180, 330, 1650); eulerRotation.x: -4; fieldOfView: 32
                            clipNear: 10; clipFar: 20000 }
        DirectionalLight { eulerRotation: Qt.vector3d(-38, -30, 0); color: "#ffeee2"; brightness: 1.4 }
        DirectionalLight { eulerRotation: Qt.vector3d(-20, 150, 0); color: "#b8c6ff"; brightness: 0.35 }

        // the floor: dark, catching a little of the light
        Model { source: "#Rectangle"; eulerRotation.x: -90; y: -100; scale: Qt.vector3d(200, 200, 1)
                materials: PrincipledMaterial { baseColor: "#0b0809"; roughness: 0.8; metalness: 0.0 } }
        // light columns, rows further and further back (out of focus, they glow)
        Repeater3D {
            model: 34
            Model {
                required property int index
                readonly property real row: index % 3
                readonly property real rnd: (Math.sin(index * 12.9898) * 43758.5453) % 1
                property real drift: 0
                source: "#Cube"
                position: Qt.vector3d(-2400 + (index * 157) % 4200 + rnd * 60, (160 + Math.abs(rnd) * 220) * (1 + row * 0.6) + drift,
                                      -1300 - row * 1100 - Math.abs(rnd) * 400)
                scale: Qt.vector3d(0.05 + row * 0.03, (3.6 + Math.abs(rnd) * 4.4) * (1 + row * 0.6), 0.05 + row * 0.03)
                materials: PrincipledMaterial {
                    baseColor: "#000000"
                    emissiveFactor: Qt.vector3d(app.accent.r * (1.1 - row * 0.25), app.accent.g * (1.1 - row * 0.25),
                                                app.accent.b * (1.1 - row * 0.25))
                    roughness: 1
                }
                SequentialAnimation on drift {  // a slow drift, so the room breathes
                    loops: Animation.Infinite
                    NumberAnimation { to: 30; duration: 4000 + index * 97; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 0; duration: 4000 + index * 97; easing.type: Easing.InOutSine }
                }
            }
        }
        Axo {
            id: axo
            art: setup.axoArt
            mood: app.axoMood
            accent: app.accent
            accent2: app.accent2
            position: Qt.vector3d(-610, -70, 0)
            eulerRotation.y: 18
            scale: Qt.vector3d(0.68, 0.68, 0.68)
        }
    }

    // what Axo says
    Rectangle {
        id: bubble
        x: 120 * app.u; y: 96 * app.u
        width: Math.min(560 * app.u, said.implicitWidth + 56 * app.u)
        height: said.implicitHeight + 40 * app.u
        radius: 22 * app.u
        color: "#e6141012"
        border.color: Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.7)
        border.width: 2 * app.u
        Text {
            id: said
            anchors.centerIn: parent
            width: Math.min(504 * app.u, implicitWidth)
            text: app.axoSays
            color: app.ink
            font.family: "Inter"; font.pixelSize: 24 * app.u; font.weight: Font.Medium
            wrapMode: Text.WordWrap
            lineHeight: 1.15
        }
        Behavior on height { NumberAnimation { duration: 180 } }
    }

    // top left: the mark and the name
    Row {
        x: 120 * app.u; y: height ? 40 * app.u : 0
        spacing: 14 * app.u
        visible: false
    }

    // ── the panel ───────────────────────────────────────────────────────────────────────────────────
    Rectangle {
        id: panel
        x: 860 * app.u; y: 72 * app.u
        width: 940 * app.u; height: 936 * app.u
        radius: 32 * app.u
        color: "#f2100c0e"
        border.color: "#1affffff"
        border.width: 1

        // the steps, as dots with names
        Row {
            id: dots
            visible: app.index >= 0
            x: 56 * app.u; y: 44 * app.u
            spacing: 10 * app.u
            Repeater {
                model: app.stepNames
                Rectangle {
                    required property int index
                    required property string modelData
                    height: 34 * app.u
                    width: index === app.index ? label.implicitWidth + 32 * app.u : 34 * app.u
                    radius: height / 2
                    color: index === app.index ? app.accent : index < app.index ? Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.35) : "#241c1f"
                    Behavior on width { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
                    Text {
                        id: label
                        anchors.centerIn: parent
                        text: index === app.index ? modelData : (index < app.index ? "✓" : index + 1)
                        color: index === app.index ? "#120a0b" : app.ink
                        font.family: "Inter"; font.pixelSize: 16 * app.u; font.weight: Font.Bold
                    }
                }
            }
        }

        Loader {
            id: body
            x: 56 * app.u; y: (app.index >= 0 ? 118 : 60) * app.u
            width: parent.width - 112 * app.u
            height: parent.height - y - 130 * app.u
            sourceComponent: ({ hello: helloPage, region: regionPage, disk: diskPage, look: lookPage, you: youPage,
                                extras: extrasPage, review: reviewPage, installing: installingPage, done: donePage })[app.page]
            onLoaded: { item.opacity = 0; fadeIn.restart() }
            NumberAnimation { id: fadeIn; target: body.item; property: "opacity"; from: 0; to: 1; duration: 260 }
        }

        // the error line and the buttons
        Text {
            visible: app.error !== ""
            x: 56 * app.u; anchors.bottom: buttons.top; anchors.bottomMargin: 18 * app.u
            text: app.error; color: "#ff6b6b"
            font.family: "Inter"; font.pixelSize: 20 * app.u; font.weight: Font.Medium
        }
        Row {
            id: buttons
            visible: app.index >= 0
            anchors.right: parent.right; anchors.rightMargin: 56 * app.u
            anchors.bottom: parent.bottom; anchors.bottomMargin: 48 * app.u
            spacing: 16 * app.u
            Pill { visible: app.index > 0; text: "Back"; onClicked: app.back() }
            Pill {
                primary: true
                danger: app.page === "review"
                text: app.page === "review" ? "Install Auxo" : "Continue"
                onClicked: {
                    if (app.page !== "review") { app.next(); return }
                    const msg = setup.check("review", app.password2)
                    if (msg) { app.error = msg; return }
                    app.go("installing")
                    setup.install()
                }
            }
        }
        Row {
            visible: app.page === "hello"
            x: 56 * app.u; anchors.bottom: parent.bottom; anchors.bottomMargin: 58 * app.u
            spacing: 26 * app.u
            LinkText { text: "Use the text installer"; onClicked: setup.textInstaller() }
            LinkText { text: "Shut down"; onClicked: setup.poweroff() }
        }
    }

    // bottom left: the name, small
    Text {
        x: 120 * app.u; y: app.height - 72 * app.u
        text: "AUXO SETUP  ·  5.10 EMBER"
        color: "#6a6063"
        font.family: "Departure Mono"; font.pixelSize: 18 * app.u; font.letterSpacing: 2
    }

    Connections {
        target: setup
        function onFinished(ok, msg) {
            if (!ok) { app.error = msg; return }
            if (!app.chessMode) app.go("done")
        }
    }
    Keys.onReturnPressed: if (app.index >= 0 && app.page !== "review") app.next()
    Keys.onEscapePressed: app.back()
    focus: true

    // ── controls ────────────────────────────────────────────────────────────────────────────────────
    component Pill: Rectangle {
        id: pill
        property string text
        property bool primary: false
        property bool danger: false
        signal clicked()
        height: 64 * app.u
        width: Math.max(170 * app.u, t.implicitWidth + 64 * app.u)
        radius: height / 2
        color: primary ? (ma.containsMouse ? Qt.lighter(app.accent, 1.12) : app.accent) : (ma.containsMouse ? "#2c2326" : "#1f181b")
        border.color: primary ? "transparent" : "#3a2f33"
        Text {
            id: t
            anchors.centerIn: parent
            text: pill.text
            color: pill.primary ? "#130b0c" : app.ink
            font.family: "Inter"; font.pixelSize: 22 * app.u; font.weight: Font.Bold
        }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pill.clicked() }
        scale: ma.pressed ? 0.97 : 1
        Behavior on scale { NumberAnimation { duration: 80 } }
    }
    component LinkText: Text {
        signal clicked()
        color: app.dim
        font.family: "Inter"; font.pixelSize: 19 * app.u; font.weight: Font.Medium
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: parent.clicked() }
    }
    component H1: Text {
        color: app.ink
        font.family: "Inter Display"; font.pixelSize: 58 * app.u; font.weight: Font.Black
        wrapMode: Text.WordWrap
    }
    component Sub: Text {
        color: app.dim
        font.family: "Inter"; font.pixelSize: 23 * app.u
        wrapMode: Text.WordWrap
        lineHeight: 1.2
    }
    component Label2: Text {
        color: "#8c8184"
        font.family: "Departure Mono"; font.pixelSize: 17 * app.u; font.letterSpacing: 1.5
    }
    // a tile you can pick: one of a set (radio) or on/off (check)
    component Tile: Rectangle {
        id: tile
        property bool on: false
        property bool enabled2: true
        signal clicked()
        radius: 20 * app.u
        color: on ? Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.13) : (tm.containsMouse ? "#1d1619" : "#171214")
        border.color: on ? app.accent : "#2a2124"
        border.width: on ? 2 * app.u : 1
        opacity: enabled2 ? 1 : 0.45
        MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; enabled: tile.enabled2
                    cursorShape: Qt.PointingHandCursor; onClicked: tile.clicked() }
        Behavior on color { ColorAnimation { duration: 140 } }
    }
    component Field: Rectangle {
        id: fld
        property alias text: input.text
        property string label
        property string hint
        property bool secret: false
        signal edited(string text)
        height: 96 * app.u
        radius: 18 * app.u
        color: "#171214"
        border.color: input.activeFocus ? app.accent : "#2a2124"
        border.width: input.activeFocus ? 2 * app.u : 1
        Label2 { x: 22 * app.u; y: 14 * app.u; text: fld.label }
        TextInput {
            id: input
            x: 22 * app.u; y: 44 * app.u; width: parent.width - 44 * app.u
            color: app.ink
            font.family: "Inter"; font.pixelSize: 28 * app.u; font.weight: Font.DemiBold
            echoMode: fld.secret ? TextInput.Password : TextInput.Normal
            passwordCharacter: "•"
            selectByMouse: true
            onTextEdited: fld.edited(text)
            Text { visible: !input.text; text: fld.hint; color: "#5a4f53"; font: input.font }
        }
    }
    component Switch2: Rectangle {
        id: sw
        property bool on: false
        signal toggled(bool v)
        width: 64 * app.u; height: 36 * app.u; radius: height / 2
        color: on ? app.accent : "#2c2326"
        Rectangle { width: 28 * app.u; height: 28 * app.u; radius: width / 2; y: 4 * app.u
                    x: sw.on ? sw.width - width - 4 * app.u : 4 * app.u; color: "#fff"
                    Behavior on x { NumberAnimation { duration: 140 } } }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: sw.toggled(!sw.on) }
    }

    // ── 1 · welcome ─────────────────────────────────────────────────────────────────────────────────
    Component {
        id: helloPage
        Column {
            spacing: 18 * app.u
            Image { source: setup.mark; width: 84 * app.u; height: 84 * app.u; sourceSize: Qt.size(168, 168) }
            H1 { text: "Welcome to Auxo"; width: parent.width; font.pixelSize: 72 * app.u }
            Sub { text: "A Linux made for making it yours. Let's set it up."; width: parent.width }
            Item { width: 1; height: 16 * app.u }
            Label2 { text: "LANGUAGE" }
            Grid {
                columns: 3
                spacing: 12 * app.u
                Repeater {
                    model: setup.locales.slice(0, 12)
                    Tile {
                        required property var modelData
                        width: (body.width - 24 * app.u) / 3; height: 66 * app.u
                        on: setup.config.locale === modelData.key
                        onClicked: setup.set("locale", modelData.key)
                        Text { anchors.verticalCenter: parent.verticalCenter; x: 20 * app.u; width: parent.width - 40 * app.u
                               text: modelData.name; elide: Text.ElideRight; color: app.ink
                               font.family: "Inter"; font.pixelSize: 20 * app.u; font.weight: Font.DemiBold }
                    }
                }
            }
        }
    }

    // ── 2 · region: keyboard and time zone ──────────────────────────────────────────────────────────
    Component {
        id: regionPage
        Column {
            spacing: 16 * app.u
            H1 { text: "Keyboard and time"; width: parent.width }
            Row {
                spacing: 24 * app.u
                Column {
                    spacing: 10 * app.u
                    width: (body.width - 24 * app.u) / 2
                    Label2 { text: "KEYBOARD" }
                    Rectangle {
                        width: parent.width; height: 470 * app.u; radius: 20 * app.u; color: "#171214"; border.color: app.line
                        ListView {
                            anchors.fill: parent; anchors.margins: 8 * app.u
                            clip: true; spacing: 4 * app.u
                            model: setup.keyboards
                            delegate: Rectangle {
                                required property var modelData
                                width: ListView.view.width; height: 52 * app.u; radius: 12 * app.u
                                readonly property bool on: setup.config.keyboard === modelData.key
                                color: on ? Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.16) : "transparent"
                                Text { anchors.verticalCenter: parent.verticalCenter; x: 16 * app.u; text: modelData.name
                                       color: parent.on ? app.ink : "#cfc5c8"; font.family: "Inter"; font.pixelSize: 20 * app.u
                                       font.weight: parent.on ? Font.Bold : Font.Normal }
                                Text { anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: 16 * app.u
                                       text: modelData.key; color: "#6c6265"; font.family: "Departure Mono"; font.pixelSize: 16 * app.u }
                                MouseArea { anchors.fill: parent; onClicked: setup.set("keyboard", modelData.key) }
                            }
                        }
                    }
                    Field { width: parent.width; label: "TRY IT"; hint: "Type here to test your keys" }
                }
                Column {
                    spacing: 10 * app.u
                    width: (body.width - 24 * app.u) / 2
                    Label2 { text: "TIME ZONE" }
                    Rectangle {
                        width: parent.width; height: 470 * app.u; radius: 20 * app.u; color: "#171214"; border.color: app.line
                        ListView {
                            anchors.fill: parent; anchors.margins: 8 * app.u
                            clip: true; spacing: 4 * app.u
                            model: setup.timezones
                            delegate: Rectangle {
                                required property string modelData
                                width: ListView.view.width; height: 52 * app.u; radius: 12 * app.u
                                readonly property bool on: setup.config.timezone === modelData
                                color: on ? Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.16) : "transparent"
                                Text { anchors.verticalCenter: parent.verticalCenter; x: 16 * app.u
                                       text: modelData.split("/").slice(-1)[0].replace("_", " ")
                                       color: parent.on ? app.ink : "#cfc5c8"; font.family: "Inter"; font.pixelSize: 20 * app.u
                                       font.weight: parent.on ? Font.Bold : Font.Normal }
                                Text { anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: 16 * app.u
                                       text: modelData.split("/")[0]; color: "#6c6265"; font.family: "Departure Mono"; font.pixelSize: 16 * app.u }
                                MouseArea { anchors.fill: parent; onClicked: setup.set("timezone", modelData) }
                            }
                        }
                    }
                    Rectangle {
                        width: parent.width; height: 96 * app.u; radius: 18 * app.u; color: "#171214"; border.color: app.line
                        Label2 { x: 22 * app.u; y: 14 * app.u; text: "IT'S NOW" }
                        Text { x: 22 * app.u; y: 40 * app.u; text: "10:42 PM  ·  " + setup.config.timezone.split("/").slice(-1)[0].replace("_", " ")
                               color: app.ink; font.family: "Inter"; font.pixelSize: 28 * app.u; font.weight: Font.DemiBold }
                    }
                }
            }
        }
    }

    // ── 3 · the drive ───────────────────────────────────────────────────────────────────────────────
    Component {
        id: diskPage
        Column {
            spacing: 16 * app.u
            H1 { text: "Where should Auxo go?"; width: parent.width }
            Repeater {
                model: setup.disks
                Tile {
                    required property var modelData
                    width: body.width; height: 128 * app.u
                    on: setup.config.disk === modelData.path
                    enabled2: modelData.usable
                    onClicked: setup.set("disk", modelData.path)
                    Image { x: 24 * app.u; y: 24 * app.u; width: 48 * app.u; height: 48 * app.u; sourceSize: Qt.size(96, 96)
                            source: setup.icon(modelData.kind === "USB" ? "usb" : "disk") }
                    Column {
                        x: 92 * app.u; y: 20 * app.u
                        spacing: 4 * app.u
                        Text { text: modelData.model + "  ·  " + modelData.size; color: app.ink
                               font.family: "Inter"; font.pixelSize: 25 * app.u; font.weight: Font.Bold }
                        Text { text: modelData.usable ? modelData.kind + "  " + modelData.path : modelData.reason
                               color: modelData.usable ? "#8c8184" : "#c98a8a"; font.family: "Departure Mono"; font.pixelSize: 17 * app.u }
                    }
                    // what's on it now
                    Row {
                        x: 92 * app.u; y: 80 * app.u
                        width: parent.width - 116 * app.u; height: 30 * app.u
                        spacing: 3 * app.u
                        Repeater {
                            model: modelData.parts
                            Rectangle {
                                required property var modelData
                                required property int index
                                width: Math.max(6 * app.u, modelData.frac * (parent.width - 3 * app.u * 4)); height: parent.height
                                radius: 8 * app.u
                                color: ["#3b3236", "#4a3d42", "#5a4a50", "#665159"][index % 4]
                                Text { anchors.centerIn: parent; visible: parent.width > 140 * app.u
                                       text: modelData.name + "  " + modelData.size; color: "#e2d8db"
                                       font.family: "Inter"; font.pixelSize: 15 * app.u; font.weight: Font.DemiBold }
                            }
                        }
                        Rectangle {
                            visible: modelData.free > 0.02
                            width: Math.max(6 * app.u, modelData.free * (parent.width - 12 * app.u)); height: parent.height
                            radius: 8 * app.u; color: "transparent"; border.color: "#3b3236"; border.width: 1
                            Text { anchors.centerIn: parent; visible: parent.width > 90 * app.u; text: "free"; color: "#8c8184"
                                   font.family: "Inter"; font.pixelSize: 15 * app.u }
                        }
                    }
                }
            }
            Row {
                spacing: 16 * app.u
                Tile {
                    width: (body.width - 16 * app.u) / 2; height: 96 * app.u
                    on: setup.config.encrypt
                    onClicked: setup.set("encrypt", !setup.config.encrypt)
                    Image { x: 22 * app.u; anchors.verticalCenter: parent.verticalCenter; width: 40 * app.u; height: 40 * app.u
                            sourceSize: Qt.size(80, 80); source: setup.icon("lock") }
                    Column { x: 80 * app.u; anchors.verticalCenter: parent.verticalCenter; spacing: 4 * app.u
                        Text { text: "Encrypt the drive"; color: app.ink; font.family: "Inter"; font.pixelSize: 21 * app.u; font.weight: Font.Bold }
                        Text { text: "A password at every start"; color: "#8c8184"; font.family: "Inter"; font.pixelSize: 17 * app.u } }
                    Switch2 { anchors.right: parent.right; anchors.rightMargin: 22 * app.u; anchors.verticalCenter: parent.verticalCenter
                              on: setup.config.encrypt; onToggled: (v) => setup.set("encrypt", v) }
                }
                Tile {
                    width: (body.width - 16 * app.u) / 2; height: 96 * app.u
                    on: setup.config.filesystem === "btrfs"
                    onClicked: setup.set("filesystem", setup.config.filesystem === "btrfs" ? "ext4" : "btrfs")
                    Image { x: 22 * app.u; anchors.verticalCenter: parent.verticalCenter; width: 40 * app.u; height: 40 * app.u
                            sourceSize: Qt.size(80, 80); source: setup.icon("update") }
                    Column { x: 80 * app.u; anchors.verticalCenter: parent.verticalCenter; spacing: 4 * app.u
                        Text { text: "Undo button (btrfs)"; color: app.ink; font.family: "Inter"; font.pixelSize: 21 * app.u; font.weight: Font.Bold }
                        Text { text: "Snapshots you can boot into"; color: "#8c8184"; font.family: "Inter"; font.pixelSize: 17 * app.u } }
                    Switch2 { anchors.right: parent.right; anchors.rightMargin: 22 * app.u; anchors.verticalCenter: parent.verticalCenter
                              on: setup.config.filesystem === "btrfs"; onToggled: (v) => setup.set("filesystem", v ? "btrfs" : "ext4") }
                }
            }
            Rectangle {
                width: body.width; height: 58 * app.u; radius: 16 * app.u
                color: "#1f1012"; border.color: "#5c1d24"
                Text { anchors.verticalCenter: parent.verticalCenter; x: 22 * app.u; width: parent.width - 44 * app.u
                       text: "Everything on " + (setup.disks.find(d => d.path === setup.config.disk) || {model: "it"}).model
                             + " will be erased.  Keep Windows? Choose partitions instead →"
                       color: "#f0b9bd"; font.family: "Inter"; font.pixelSize: 18 * app.u; elide: Text.ElideRight }
            }
        }
    }

    // ── 4 · the look: style and colour (the whole screen follows the colour) ──────────────────────────
    Component {
        id: lookPage
        Column {
            spacing: 16 * app.u
            H1 { text: "Make it yours"; width: parent.width }
            Label2 { text: "STYLE" }
            Grid {
                columns: 4; spacing: 12 * app.u
                Repeater {
                    model: setup.styles
                    Tile {
                        required property var modelData
                        width: (body.width - 36 * app.u) / 4; height: 134 * app.u
                        on: setup.config.style === modelData.key
                        onClicked: setup.set("style", modelData.key)
                        // a little drawing of the desktop in that style
                        Rectangle {
                            id: mini
                            x: 10 * app.u; y: 10 * app.u; width: parent.width - 20 * app.u; height: 72 * app.u
                            radius: (k === "tiling" || k === "neon" || k === "retro" ? 4 : 10) * app.u
                            clip: true
                            readonly property string k: modelData.key
                            readonly property bool light: false
                            readonly property color win: light ? "#f2ffffff" : (k === "retro" ? "#c0c0c0" : "#cc1a1416")
                            gradient: Gradient {
                                GradientStop { position: 0; color: mini.k === "neon" ? "#2a0b3d" : mini.k === "zen" ? "#2a3044" : mini.k === "obsidian" ? "#160204"
                                                                 : mini.k === "pixel" ? "#1b1430" : mini.k === "eclipse" ? "#2a2a2a"
                                                                 : mini.k === "tiling" ? "#0d1210" : Qt.darker(app.accent, 3.2) }
                                GradientStop { position: 1; color: mini.k === "neon" ? "#05060f" : mini.k === "zen" ? "#0e1018" : mini.k === "obsidian" ? "#000000"
                                                                 : mini.k === "pixel" ? "#07050d" : mini.k === "eclipse" ? "#050505" : "#0b0809" }
                            }
                            // bars
                            Rectangle { visible: mini.k === "auxo"; x: 8 * app.u; y: 6 * app.u; width: parent.width - 16 * app.u
                                        height: 11 * app.u; radius: 6 * app.u; color: mini.light ? "#ccffffff" : "#d9000000" }
                            Rectangle { visible: mini.k === "auxo"; anchors.horizontalCenter: parent.horizontalCenter
                                        anchors.bottom: parent.bottom; anchors.bottomMargin: 5 * app.u; width: 90 * app.u
                                        height: 13 * app.u; radius: 5 * app.u; color: mini.light ? "#aaffffff" : "#66ffffff" }
                            Rectangle { visible: mini.k === "neon" || mini.k === "tiling"; width: parent.width; height: 10 * app.u
                                        color: mini.k === "neon" ? "#e60b0616" : "#f2000000"
                                        Rectangle { visible: mini.k === "neon"; anchors.bottom: parent.bottom; width: parent.width; height: 1.5 * app.u; color: "#ff2bd6" } }
                            Rectangle { visible: mini.k === "zen"; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom
                                        anchors.bottomMargin: 6 * app.u; width: 60 * app.u; height: 11 * app.u; radius: 6 * app.u; color: "#e6000000" }
                            Rectangle { visible: mini.k === "mac"; width: parent.width; height: 10 * app.u; color: "#99000000"; radius: 0 }
                            Rectangle { visible: mini.k === "mac"; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom
                                        anchors.bottomMargin: 5 * app.u; width: 120 * app.u; height: 16 * app.u; radius: 6 * app.u; color: "#55ffffff"
                                        Row { anchors.centerIn: parent; spacing: 4 * app.u
                                              Repeater { model: 6; Rectangle { width: 10 * app.u; height: 10 * app.u; radius: 3 * app.u; color: index === 2 ? app.accent : "#ccffffff" } } } }
                            Rectangle { visible: mini.k === "windows"; anchors.bottom: parent.bottom; width: parent.width; height: 16 * app.u
                                        color: "#cc111111"; radius: 0
                                        Row { anchors.centerIn: parent; spacing: 4 * app.u
                                              Repeater { model: 5; Rectangle { width: 10 * app.u; height: 10 * app.u; radius: 2 * app.u; color: index === 0 ? app.accent : "#aaffffff" } } } }
                            Rectangle { visible: mini.k === "retro"; anchors.bottom: parent.bottom; width: parent.width; height: 16 * app.u; color: "#c0c0c0"
                                        Rectangle { x: 3 * app.u; y: 2 * app.u; width: 40 * app.u; height: 12 * app.u; color: "#c0c0c0"; border.color: "#404040" } }
                            Rectangle { visible: mini.k === "obsidian"; anchors.bottom: parent.bottom; width: parent.width; height: 12 * app.u
                                        color: "#f2050505"
                                        Rectangle { width: parent.width; height: 1.5 * app.u; color: "#e11d2e" } }
                            Rectangle { visible: mini.k === "pixel" || mini.k === "eclipse"; x: 8 * app.u; y: 6 * app.u; width: parent.width - 16 * app.u
                                        height: (mini.k === "eclipse" ? 8 : 11) * app.u; radius: (mini.k === "pixel" ? 0 : 4) * app.u
                                        color: mini.k === "pixel" ? "#1a1a2e" : "#cc000000"; border.width: (mini.k === "pixel" ? 1.5 : 0) * app.u
                                        border.color: app.accent }
                            Rectangle { visible: mini.k === "pixel"; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom
                                        anchors.bottomMargin: 5 * app.u; width: 80 * app.u; height: 13 * app.u; color: "#1a1a2e"
                                        border.width: 1.5 * app.u; border.color: app.accent }
                            // windows
                            Rectangle { visible: mini.k === "retro"; x: 26 * app.u; y: 10 * app.u; width: parent.width * 0.55; height: 44 * app.u; color: "#c0c0c0"
                                        Rectangle { width: parent.width; height: 10 * app.u; color: "#000080" } }
                            Rectangle { visible: mini.k === "tiling"; x: 4 * app.u; y: 14 * app.u; width: parent.width / 2 - 6 * app.u; height: parent.height - 18 * app.u
                                        color: "#1a1f1c"; border.color: app.accent; border.width: 1.5 * app.u }
                            Rectangle { visible: mini.k === "tiling"; x: parent.width / 2 + 2 * app.u; y: 14 * app.u; width: parent.width / 2 - 6 * app.u
                                        height: parent.height - 18 * app.u; color: "#141815"; border.color: "#33ffffff"; border.width: 1 * app.u }
                            Rectangle { visible: mini.k !== "retro" && mini.k !== "tiling"; x: parent.width * 0.27; y: (mini.k === "zen" ? 14 : 19) * app.u
                                        width: parent.width * 0.46; height: 36 * app.u; radius: (mini.k === "neon" || mini.k === "obsidian" || mini.k === "pixel" ? 0 : 7) * app.u
                                        color: mini.win; border.width: (mini.k === "zen" ? 0 : 1.5) * app.u
                                        border.color: mini.k === "neon" ? "#22e6ff" : mini.k === "obsidian" ? "#e11d2e" : mini.k === "eclipse" ? "#e8e8e8" : Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.6) }
                        }
                        Image {
                            x: mini.x; y: mini.y; width: mini.width; height: mini.height
                            visible: status === Image.Ready
                            source: modelData.picture || ""
                            fillMode: Image.PreserveAspectCrop; smooth: true; mipmap: true; asynchronous: true
                            sourceSize.width: 480
                        }
                        Text { x: 12 * app.u; y: 88 * app.u; text: modelData.name; color: app.ink
                               font.family: "Inter"; font.pixelSize: 17 * app.u; font.weight: Font.Bold }
                        Text { x: 12 * app.u; y: 110 * app.u; width: parent.width - 24 * app.u; text: modelData.line; elide: Text.ElideRight
                               color: "#8c8184"; font.family: "Inter"; font.pixelSize: 12 * app.u }
                    }
                }
            }
            Label2 { text: "COLOUR  ·  " + (setup.accents.find(a => a.key === setup.config.accent) || {name: ""}).name.toUpperCase() }
            Row {
                spacing: 12 * app.u
                Repeater {
                    model: setup.accents
                    Rectangle {
                        required property var modelData
                        readonly property bool on: setup.config.accent === modelData.key
                        width: 54 * app.u; height: 54 * app.u; radius: width / 2
                        gradient: Gradient { GradientStop { position: 0; color: modelData.hex } GradientStop { position: 1; color: modelData.hex2 } }
                        border.color: on ? "#ffffff" : "transparent"; border.width: 3 * app.u
                        scale: on ? 1.12 : 1
                        Behavior on scale { NumberAnimation { duration: 140 } }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: setup.set("accent", modelData.key) }
                    }
                }
            }
        }
    }

    // ── 5 · you ─────────────────────────────────────────────────────────────────────────────────────
    Component {
        id: youPage
        Column {
            spacing: 16 * app.u
            H1 { text: "Who's this for?"; width: parent.width }
            Field {
                width: body.width; label: "YOUR NAME"; hint: "Rxvy"; text: setup.config.fullname
                onEdited: (t) => { setup.set("fullname", t); setup.set("username", setup.suggestUser(t)) }
            }
            Row {
                spacing: 16 * app.u
                Field { width: (body.width - 16 * app.u) / 2; label: "USERNAME"; hint: "rxvy"; text: setup.config.username
                        onEdited: (t) => setup.set("username", t) }
                Field { width: (body.width - 16 * app.u) / 2; label: "COMPUTER NAME"; hint: "auxo"; text: setup.config.hostname
                        onEdited: (t) => setup.set("hostname", t) }
            }
            Field {
                id: pw
                width: body.width; label: "PASSWORD"; hint: "Something you'll remember"; secret: true
                text: setup.demo ? "correct horse 42!" : ""
                onEdited: (t) => setup.set("password", t)
            }
            Row {
                spacing: 10 * app.u
                readonly property int score: setup.strength(pw.text)
                Repeater {
                    model: 4
                    Rectangle { required property int index; width: (body.width - 30 * app.u) / 4 - 60 * app.u; height: 8 * app.u; radius: 4 * app.u
                                color: index < parent.score ? (parent.score >= 3 ? "#34d399" : parent.score === 2 ? "#fbbf24" : "#f87171") : "#2a2124" }
                }
                Text { text: ["Too short", "Weak", "Okay", "Strong", "Very strong"][parent.score]; color: "#8c8184"
                       font.family: "Inter"; font.pixelSize: 17 * app.u; anchors.verticalCenter: parent.verticalCenter }
            }
            Field { width: body.width; label: "PASSWORD AGAIN"; hint: "The same again"; secret: true
                    text: app.password2; onEdited: (t) => app.password2 = t }
            Row {
                spacing: 14 * app.u
                Switch2 { on: true }
                Text { anchors.verticalCenter: parent.verticalCenter; text: "Log in by myself (no password at start)"
                       color: "#cfc5c8"; font.family: "Inter"; font.pixelSize: 19 * app.u }
            }
        }
    }

    // ── 6 · extras ──────────────────────────────────────────────────────────────────────────────────
    Component {
        id: extrasPage
        Column {
            spacing: 16 * app.u
            H1 { text: "A few extras"; width: parent.width }
            Grid {
                columns: 2; spacing: 14 * app.u
                Repeater {
                    model: setup.extras
                    Tile {
                        required property var modelData
                        width: (body.width - 14 * app.u) / 2; height: 104 * app.u
                        on: modelData.on
                        enabled2: setup.online || !modelData.online
                        onClicked: setup.set("extra", [modelData.key, !modelData.on])
                        Image { x: 22 * app.u; anchors.verticalCenter: parent.verticalCenter; width: 42 * app.u; height: 42 * app.u
                                sourceSize: Qt.size(84, 84); source: modelData.icon }
                        Column { x: 82 * app.u; anchors.verticalCenter: parent.verticalCenter; spacing: 3 * app.u
                                 width: parent.width - 180 * app.u
                            Text { text: modelData.title; color: app.ink; font.family: "Inter"; font.pixelSize: 21 * app.u; font.weight: Font.Bold }
                            Text { text: modelData.line; color: "#8c8184"; font.family: "Inter"; font.pixelSize: 16 * app.u
                                   width: parent.width; elide: Text.ElideRight } }
                        Switch2 { anchors.right: parent.right; anchors.rightMargin: 20 * app.u; anchors.verticalCenter: parent.verticalCenter
                                  on: modelData.on; onToggled: (v) => setup.set("extra", [modelData.key, v]) }
                    }
                }
            }
            Label2 { text: "APPS" }
            Flow {
                width: body.width; spacing: 10 * app.u
                Repeater {
                    model: setup.apps
                    Rectangle {
                        required property var modelData
                        height: 50 * app.u; width: an.implicitWidth + 40 * app.u; radius: height / 2
                        color: modelData.on ? Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.18) : "#171214"
                        border.color: modelData.on ? app.accent : "#2a2124"
                        Text { id: an; anchors.centerIn: parent; text: (modelData.on ? "✓  " : "+  ") + modelData.name
                               color: app.ink; font.family: "Inter"; font.pixelSize: 18 * app.u; font.weight: Font.DemiBold }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: setup.set("app", [modelData.key, !modelData.on]) }
                    }
                }
            }
        }
    }

    // ── 7 · review ──────────────────────────────────────────────────────────────────────────────────
    Component {
        id: reviewPage
        Column {
            spacing: 12 * app.u
            H1 { text: "Ready to install"; width: parent.width }
            Repeater {
                model: {
                    const c = setup.config
                    const d = setup.disks.find(x => x.path === c.disk) || { model: "?", size: "" }
                    const st = setup.styles.find(x => x.key === c.style) || { name: c.style }
                    const ac = setup.accents.find(x => x.key === c.accent) || { name: c.accent }
                    return [
                        { k: "DRIVE", v: d.model + " (" + d.size + "), erased" + (c.encrypt ? ", encrypted" : ""), p: "disk" },
                        { k: "LOOK", v: st.name + " style in " + ac.name, p: "look" },
                        { k: "YOU", v: (c.fullname || "?") + "  ·  " + (c.username || "?") + " on " + c.hostname, p: "you" },
                        { k: "REGION", v: c.keyboard.toUpperCase() + " keyboard  ·  " + c.timezone.replace("_", " "), p: "region" },
                        { k: "EXTRAS", v: c.extras.length + " extras, " + c.packages.length + " apps", p: "extras" }]
                }
                Rectangle {
                    required property var modelData
                    width: body.width; height: 86 * app.u; radius: 18 * app.u; color: "#171214"; border.color: app.line
                    Label2 { x: 24 * app.u; y: 16 * app.u; text: modelData.k }
                    Text { x: 24 * app.u; y: 42 * app.u; width: parent.width - 160 * app.u; text: modelData.v; elide: Text.ElideRight
                           color: app.ink; font.family: "Inter"; font.pixelSize: 22 * app.u; font.weight: Font.DemiBold }
                    LinkText { anchors.right: parent.right; anchors.rightMargin: 24 * app.u; anchors.verticalCenter: parent.verticalCenter
                               text: "Change"; color: app.accent; onClicked: app.go(modelData.p) }
                }
            }
        }
    }

    // ── installing (and chess with Axo while you wait) ──────────────────────────────────────────────
    Component {
        id: installingPage
        Item {
            id: inst
            readonly property real p: setup.progress
            // the progress, big (or small, above the board, while you play)
            Column {
                visible: !app.chessMode
                anchors.centerIn: parent
                spacing: 24 * app.u
                Item {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 280 * app.u; height: 280 * app.u
                    Canvas {
                        anchors.fill: parent
                        property real p: inst.p
                        property color c: app.accent
                        onPChanged: requestPaint()
                        onCChanged: requestPaint()
                        onPaint: {
                            const g = getContext("2d"), w = width, r = w / 2 - 14 * app.u
                            g.reset()
                            g.lineWidth = 16 * app.u
                            g.lineCap = "round"
                            g.strokeStyle = "#241c1f"
                            g.beginPath(); g.arc(w / 2, w / 2, r, 0, Math.PI * 2); g.stroke()
                            g.strokeStyle = c
                            g.beginPath(); g.arc(w / 2, w / 2, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * p); g.stroke()
                        }
                    }
                    Text { anchors.centerIn: parent; text: Math.round(inst.p * 100) + "%"; color: app.ink
                           font.family: "Inter Display"; font.pixelSize: 72 * app.u; font.weight: Font.Black }
                }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: setup.stepText || "Starting"; color: app.ink
                       font.family: "Inter"; font.pixelSize: 28 * app.u; font.weight: Font.Bold }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: "This takes a few minutes"; color: "#8c8184"
                       font.family: "Inter"; font.pixelSize: 20 * app.u }
                Item { width: 1; height: 14 * app.u }
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 700 * app.u; height: 136 * app.u; radius: 22 * app.u; color: "#171214"; border.color: app.line
                    property int tip: 0
                    readonly property var tips: [
                        "Press Super to open the launcher. Type to search apps, files and settings.",
                        "auxo-tweak changes anything from the terminal: colours, gaps, fonts, the style.",
                        "Change the theme and your wallpaper changes colour with it."]
                    Timer { interval: 6000; running: true; repeat: true; onTriggered: parent.tip = (parent.tip + 1) % parent.tips.length }
                    Label2 { x: 28 * app.u; y: 22 * app.u; text: "DID YOU KNOW"; color: app.accent }
                    Text { x: 28 * app.u; y: 52 * app.u; width: parent.width - 56 * app.u; text: parent.tips[parent.tip]
                           color: "#e6dcdf"; wrapMode: Text.WordWrap; font.family: "Inter"; font.pixelSize: 21 * app.u; lineHeight: 1.2 }
                }
                Pill { anchors.horizontalCenter: parent.horizontalCenter; primary: true; text: "Play chess with Axo while you wait"
                       onClicked: app.chessMode = true }
            }

            // ── the chess ──
            Item {
                visible: app.chessMode
                anchors.fill: parent
                // the install, small, along the top
                Rectangle {
                    id: mini
                    width: parent.width; height: 74 * app.u; radius: 18 * app.u
                    color: setup.installed ? Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.16) : "#171214"
                    border.color: setup.installed ? app.accent : app.line
                    Text { x: 22 * app.u; anchors.verticalCenter: parent.verticalCenter
                           text: setup.installed ? "✓  Auxo is installed. Finish your game, then restart."
                                                 : Math.round(setup.progress * 100) + "%   " + (setup.stepText || "Installing")
                           color: app.ink; font.family: "Inter"; font.pixelSize: 20 * app.u; font.weight: Font.Bold }
                    Rectangle { visible: !setup.installed; x: 0; anchors.bottom: parent.bottom; height: 4 * app.u; radius: 2 * app.u
                                width: parent.width * setup.progress; color: app.accent }
                    Pill { visible: setup.installed; anchors.right: parent.right; anchors.rightMargin: 12 * app.u
                           anchors.verticalCenter: parent.verticalCenter; height: 52 * app.u; primary: true; text: "Restart"
                           onClicked: setup.reboot() }
                }
                ChessBoard {
                    id: board
                    y: mini.height + 20 * app.u
                    size: Math.min(parent.width - 260 * app.u, parent.height - y)
                }
                // the side: whose move, what's been taken, the level, a new game
                Column {
                    x: board.size + 28 * app.u; y: board.y + 6 * app.u
                    width: parent.width - x
                    spacing: 14 * app.u
                    Label2 { text: "AXO" }
                    Text { text: setup.chessStatus; color: setup.chessStatus === "You win!" ? app.accent : app.ink
                           width: parent.width; wrapMode: Text.WordWrap
                           font.family: "Inter Display"; font.pixelSize: 30 * app.u; font.weight: Font.Black }
                    Flow { width: parent.width; spacing: 2 * app.u
                           Repeater { model: setup.chessTaken[0]
                                      Image { required property string modelData; width: 28 * app.u; height: 56 * app.u; fillMode: Image.PreserveAspectFit
                                              source: setup.chessArt + "/" + (modelData === modelData.toUpperCase() ? "w" : "b") + modelData.toUpperCase() + ".png" } } }
                    Item { width: 1; height: 8 * app.u }
                    Label2 { text: "LEVEL" }
                    Column {
                        spacing: 8 * app.u
                        Repeater {
                            model: [["easy", "Easy"], ["normal", "Normal"], ["hard", "Hard"]]
                            Rectangle {
                                required property var modelData
                                width: 200 * app.u; height: 48 * app.u; radius: 14 * app.u
                                readonly property bool on: setup.chessLevelName === modelData[0]
                                color: on ? Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.16) : "#171214"
                                border.color: on ? app.accent : app.line
                                Text { anchors.centerIn: parent; text: modelData[1]; color: app.ink
                                       font.family: "Inter"; font.pixelSize: 18 * app.u; font.weight: Font.DemiBold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: setup.chessLevel(modelData[0]) }
                            }
                        }
                    }
                    Item { width: 1; height: 8 * app.u }
                    Pill { text: "New game"; width: 200 * app.u; height: 54 * app.u; onClicked: setup.chessNew() }
                    Pill { text: setup.installed ? "Finish" : "Progress"; width: 200 * app.u; height: 54 * app.u
                           onClicked: { app.chessMode = false; if (setup.installed) app.go("done") } }
                }
            }
        }
    }

    // the board: the photoreal walnut board and the boxwood & ebony set (the same as Auxo Chess)
    component ChessBoard: Item {
        id: cb
        property real size: 600
        readonly property real frame: size * 0.065
        readonly property real cell: (size - 2 * frame) / 8
        width: size; height: size
        function sqX(sq) { return frame + (sq % 8) * cell }
        function sqY(sq) { return frame + (7 - Math.floor(sq / 8)) * cell }
        Image { anchors.fill: parent; source: setup.chessArt + "/board-walnut.jpg"; smooth: true; mipmap: true
                Rectangle { anchors.fill: parent; color: "transparent"; radius: 8 * app.u } }
        Repeater {
            model: setup.chessLast
            Rectangle { required property int modelData; x: cb.sqX(modelData); y: cb.sqY(modelData); width: cb.cell; height: cb.cell
                        color: "#f5d76e"; opacity: 0.32 }
        }
        Rectangle { visible: setup.chessSel >= 0; x: cb.sqX(setup.chessSel); y: cb.sqY(setup.chessSel); width: cb.cell; height: cb.cell
                    color: app.accent; opacity: 0.42 }
        Rectangle { visible: setup.chessCheck >= 0; x: cb.sqX(setup.chessCheck); y: cb.sqY(setup.chessCheck); width: cb.cell; height: cb.cell
                    color: "#ff2a1a"; opacity: 0.5 }
        Repeater {
            model: setup.chessTargets
            Rectangle { required property int modelData
                        readonly property bool takes: setup.chessBoard[modelData] !== ""
                        x: cb.sqX(modelData) + cb.cell * (takes ? 0.06 : 0.35); y: cb.sqY(modelData) + cb.cell * (takes ? 0.06 : 0.35)
                        width: cb.cell * (takes ? 0.88 : 0.3); height: width; radius: width / 2
                        color: takes ? "transparent" : app.accent; opacity: 0.8
                        border.color: app.accent; border.width: takes ? 5 * app.u : 0 }
        }
        // the pieces, back rank first so the tall ones stand in front of the ones behind
        Repeater {
            model: 64
            Image {
                required property int index
                readonly property int sq: (7 - Math.floor(index / 8)) * 8 + index % 8
                readonly property string p: setup.chessBoard[sq] || ""
                visible: p !== ""
                width: cb.cell * 1.25; height: cb.cell * 2.5
                x: cb.sqX(sq) + (cb.cell - width) / 2
                y: cb.sqY(sq) + cb.cell * 0.62 - height * 0.75
                z: Math.floor(index / 8)
                source: p ? setup.chessArt + "/" + (p === p.toUpperCase() ? "w" : "b") + p.toUpperCase() + ".png" : ""
                smooth: true; mipmap: true
            }
        }
        MouseArea {
            anchors.fill: parent; anchors.margins: cb.frame
            cursorShape: Qt.PointingHandCursor
            onClicked: (e) => {
                const f = Math.floor(e.x / cb.cell), r = 7 - Math.floor(e.y / cb.cell)
                if (f >= 0 && f < 8 && r >= 0 && r < 8) setup.chessPress(r * 8 + f)
            }
        }
    }

    // ── done ────────────────────────────────────────────────────────────────────────────────────────
    Component {
        id: donePage
        Item {
            Column {
                anchors.centerIn: parent
                spacing: 22 * app.u
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 140 * app.u; height: 140 * app.u; radius: width / 2; color: Qt.rgba(app.accent.r, app.accent.g, app.accent.b, 0.16)
                    border.color: app.accent; border.width: 3 * app.u
                    Text { anchors.centerIn: parent; text: "✓"; color: app.accent; font.pixelSize: 76 * app.u; font.weight: Font.Black }
                }
                H1 { anchors.horizontalCenter: parent.horizontalCenter; text: "Auxo is installed"; horizontalAlignment: Text.AlignHCenter }
                Sub { anchors.horizontalCenter: parent.horizontalCenter; width: 640 * app.u; horizontalAlignment: Text.AlignHCenter
                      text: "Take the USB out, then restart. Your desktop is waiting, in " +
                            (setup.accents.find(a => a.key === setup.config.accent) || {name: ""}).name + "." }
                Item { width: 1; height: 20 * app.u }
                Pill { anchors.horizontalCenter: parent.horizontalCenter; primary: true; text: "Restart now"; onClicked: setup.reboot() }
            }
            // a little confetti
            Repeater {
                model: 40
                Rectangle {
                    required property int index
                    readonly property real r: (Math.sin(index * 78.233) * 43758.5453) % 1
                    readonly property real r2: Math.abs((Math.sin(index * 12.9898 + 4.1) * 24634.6345) % 1)
                    width: (8 + Math.abs(r) * 10) * app.u; height: width * 0.5; radius: 2
                    color: [app.accent, app.accent2, "#ffffff"][index % 3]
                    x: (Math.abs(r) * 0.96) * body.width
                    rotation: r * 360
                    y: -40 * app.u
                    SequentialAnimation on y {
                        loops: Animation.Infinite
                        PauseAnimation { duration: r2 * 2600 }
                        NumberAnimation { from: -40 * app.u; to: body.height + 40 * app.u; duration: 2400 + r2 * 2200 }
                    }
                }
            }
        }
    }
}
