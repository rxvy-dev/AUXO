pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Pipewire
import Quickshell.Io

// Speaker and microphone volume (PipeWire). `changed` fires when the volume moves, for the OSD.
Singleton {
    id: root
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var source: Pipewire.defaultAudioSource
    readonly property bool ready: !!(sink && sink.audio)
    readonly property real volume: ready ? sink.audio.volume : 0
    readonly property bool muted: ready ? sink.audio.muted : false
    readonly property real micVolume: source && source.audio ? source.audio.volume : 0
    readonly property bool micMuted: source && source.audio ? source.audio.muted : false
    readonly property string icon: muted || volume <= 0.001 ? "volume-x" : volume < 0.34 ? "volume-1"
                                   : volume < 0.67 ? "volume-2" : "volume-3"
    signal changed()
    property real _last: -1
    onVolumeChanged: { if (_last >= 0 && Math.abs(volume - _last) > 0.004) changed(); _last = volume }
    onMutedChanged: if (_last >= 0) changed()

    // every speaker/headphone (outputs), microphone (inputs) and app that's playing (streams)
    readonly property var nodes: Pipewire.nodes.values
    // (isSink / isStream / audio are known before a node is tracked; its properties aren't)
    readonly property var outputs: nodes.filter(n => n.audio && n.isSink && !n.isStream)
    readonly property var inputs: nodes.filter(n => n.audio && !n.isSink && !n.isStream)
    readonly property var streams: nodes.filter(n => n.audio && n.isStream && !n.isSink)
    function label(n) {
        if (!n) return ""
        const p = n.properties || {}
        return n.description || p["node.description"] || n.nickname || p["application.name"] || n.name || "Unknown"
    }

    PwObjectTracker { objects: [root.sink, root.source].concat(root.outputs, root.inputs, root.streams) }

    // the device everything plays on / records from (PipeWire remembers the choice)
    // wpctl tells WirePlumber directly (and it remembers it); Quickshell's own setting alone
    // didn't always reach WirePlumber, which is why the device sometimes wouldn't change
    function setOutput(n) { if (!n) return; Pipewire.preferredDefaultAudioSink = n; Quickshell.execDetached(["wpctl", "set-default", String(n.id)]) }
    function setInput(n) { if (!n) return; Pipewire.preferredDefaultAudioSource = n; Quickshell.execDetached(["wpctl", "set-default", String(n.id)]) }
    // by (part of) its name, for keys and scripts: `auxo-shell output headphones`; empty = the next one
    function setOutputNamed(name) {
        const q = (name || "").toLowerCase()
        if (root.outChoices.length) {           // every port of every card (auxo-audio)
            const cs = root.outChoices
            const at = cs.findIndex(c => c.current)
            const c = q ? cs.find(c => c.label.toLowerCase().includes(q)) : cs[(at + 1) % cs.length]
            if (c) useChoice(c, false)
            return c ? c.label : ""
        }
        const i = root.outputs.indexOf(root.sink)
        const n = q ? root.outputs.find(o => label(o).toLowerCase().includes(q))
                    : root.outputs[(i + 1) % Math.max(1, root.outputs.length)]
        if (n) setOutput(n)
        return n ? label(n) : ""
    }
    // every output/input the PC has, the way people think of them: "Headphones · Built-in audio",
    // "HDMI / DisplayPort · Graphics card", even when the card's profile hides it right now
    // (auxo-audio; picking one switches the card's profile and port and moves what's playing).
    // Empty when pactl isn't there: the sound page falls back to the PipeWire lists above.
    property var outChoices: []
    property var inChoices: []
    function refreshChoices() { outProc.running = false; outProc.running = true; inProc.running = false; inProc.running = true }
    function useChoice(c, input) {
        Quickshell.execDetached(["auxo-audio", input ? "use-input" : "use", c.id])
        // show it straight away; the next refresh says what really happened
        const list = (input ? inChoices : outChoices).map(x => Object.assign({}, x, { current: x.id === c.id }))
        if (input) inChoices = list; else outChoices = list
        settle.restart()
    }
    Timer { id: settle; interval: 900; onTriggered: root.refreshChoices() }
    onSinkChanged: settle.restart()
    onSourceChanged: settle.restart()
    Process {
        id: outProc
        command: ["auxo-audio", "list", "--json"]
        stdout: StdioCollector { onStreamFinished: { try { root.outChoices = JSON.parse(text) } catch (e) { root.outChoices = [] } } }
    }
    Process {
        id: inProc
        command: ["auxo-audio", "list", "--json", "--input"]
        stdout: StdioCollector { onStreamFinished: { try { root.inChoices = JSON.parse(text) } catch (e) { root.inChoices = [] } } }
    }
    Component.onCompleted: refreshChoices()

    function setStreamVolume(n, v) { if (n && n.audio) { n.audio.muted = false; n.audio.volume = Math.max(0, Math.min(1.5, v)) } }

    function setVolume(v) { if (ready) { sink.audio.muted = false; sink.audio.volume = Math.max(0, Math.min(1.5, v)) } }
    function toggleMute() { if (ready) sink.audio.muted = !sink.audio.muted }
    function toggleMic() { if (source && source.audio) source.audio.muted = !source.audio.muted }
}
