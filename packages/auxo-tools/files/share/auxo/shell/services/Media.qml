pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Mpris

// The player that matters: the one playing, else the last one that played.
Singleton {
    id: root
    readonly property var players: Mpris.players.values
    property var player: null
    readonly property bool active: !!player
    readonly property bool playing: !!player && player.isPlaying
    readonly property string title: player ? (player.trackTitle || player.identity || "") : ""
    readonly property string artist: player ? (player.trackArtist || "") : ""
    readonly property string art: player ? (player.trackArtUrl || "") : ""
    readonly property real position: player && player.positionSupported ? player.position : 0
    readonly property real length: player && player.lengthSupported ? player.length : 0

    function pick() {
        const ps = Mpris.players.values
        const p = ps.find(x => x.isPlaying) || (ps.indexOf(player) >= 0 ? player : ps[0]) || null
        if (p !== player) player = p
    }
    Connections { target: Mpris.players; function onValuesChanged() { root.pick() } }
    Timer { interval: 1000; running: true; repeat: true; onTriggered: { root.pick(); if (root.player) root.player.positionChanged() } }
    Component.onCompleted: pick()

    function toggle() { if (player && player.canTogglePlaying) player.togglePlaying() }
    function next() { if (player && player.canGoNext) player.next() }
    function previous() { if (player && player.canGoPrevious) player.previous() }
}
