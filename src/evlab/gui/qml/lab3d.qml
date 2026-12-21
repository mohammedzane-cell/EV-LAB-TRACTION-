// EV-LAB · 3D laboratory scene. Draws what the bridge (scene3d_bridge.SceneBridge) gives it:
// part meshes from core.scene3d, explosion, visibility, colours, angles and power-flow markers.
// No physics in this file: every number comes from Python (core).
import QtQuick
import QtQuick3D
import QtQuick3D.Helpers

Item {
    id: root
    objectName: "lab3dRoot"

    property bool orthographic: false
    property string isolatedGroup: ""
    function shown(group, key) {
        if (isolatedGroup !== "") return group === isolatedGroup
        return bridge.visibleGroups[group] !== false && (group !== "body" || root.skinVisible(key))
    }
    property bool inspection: bridge.scene === "studio"

    function project(x, y, z) { return view.mapFrom3DScene(Qt.vector3d(x, y, z)) }

    function skinVisible(key) {
        return bridge.bodyMode !== "bare" && (bridge.bodyMode !== "cutaway" || key.endsWith("_left"))
    }

    function angleFor(spin) {
        if (spin === "motor") return bridge.angleMotor
        if (spin === "intermediate") return bridge.angleIntermediate
        if (spin === "wheel") return bridge.angleWheel
        return 0
    }

    // camera presets: orbit angles (deg) and distance in scene radii
    function setView(preset) {
        orbit.position = Qt.vector3d(bridge.centre[0], bridge.centre[1], bridge.centre[2])
        var d = bridge.radius * (bridge.scene === "powertrain" ? 4.1 : 3.0)
        if (preset === "front") orbit.eulerRotation = Qt.vector3d(0, 0, 0)
        else if (preset === "side") orbit.eulerRotation = Qt.vector3d(0, 90, 0)
        else if (preset === "top") orbit.eulerRotation = Qt.vector3d(-89, 0, 0)
        else if (root.inspection) orbit.eulerRotation = Qt.vector3d(-21, 54, 0)
        else if (bridge.scene === "powertrain") orbit.eulerRotation = Qt.vector3d(-15, 51, 0)
        else orbit.eulerRotation = Qt.vector3d(-18, 62, 0)
        cam.position = Qt.vector3d(0, 0, (root.inspection && preset === "front") ? d * .8 : d)
        cam.eulerRotation = Qt.vector3d(0, 0, 0)
    }

    Rectangle { anchors.fill: parent; color: bridge.theme.background }

    View3D {
        id: view
        objectName: "view3d"
        anchors.fill: parent
        camera: root.orthographic ? parallel : cam
        Texture {
            id: studio
            source: bridge.quality === "low" ? "" : "studio.ktx"
        }
        environment: SceneEnvironment {
            lightProbe: bridge.quality === "low" ? null : studio
            probeExposure: 1.2
            tonemapMode: root.inspection ? SceneEnvironment.TonemapModeNone : SceneEnvironment.TonemapModeAces
            backgroundMode: SceneEnvironment.Color
            clearColor: bridge.theme.background
            antialiasingMode: bridge.quality === "low" ? SceneEnvironment.NoAA : SceneEnvironment.MSAA
            antialiasingQuality: bridge.quality === "high" ? SceneEnvironment.High : SceneEnvironment.Medium
        }

        Node {
            id: orbit
            objectName: "orbit"
            eulerRotation: Qt.vector3d(-20, 42, 0)
            OrthographicCamera {
                id: parallel
                z: cam.z
                clipNear: 1
                clipFar: 80000
                horizontalMagnification: Math.max(1,view.height) / (2 * Math.max(cam.z, 1) * Math.tan(cam.fieldOfView * Math.PI/360))
                verticalMagnification: horizontalMagnification
            }
            PerspectiveCamera {
                id: cam
                objectName: "camera"
                z: 900
                // Keep end shields in view as the assembly opens, preserving manual orbit and zoom.
                fieldOfView: root.inspection ? Math.min(115, (32 + 53 * bridge.explode) * Math.max(1, view.height / Math.max(1,view.width)))
                                             : 32 + (bridge.scene === "motor" ? 46 : 10) * bridge.explode
                clipNear: bridge.scene === "powertrain" ? 30 : 5
                clipFar: 80000
                // head light: follows the camera
                DirectionalLight { brightness: 0.55; ambientColor: Qt.rgba(0.22, 0.23, 0.25, 1.0) }
            }
        }
        DirectionalLight {
            eulerRotation: Qt.vector3d(-55, 25, 0)
            brightness: 1.0
            castsShadow: bridge.quality === "high"
            shadowMapQuality: Light.ShadowMapQualityMedium
            shadowMapFar: bridge.radius * 5
        }
        DirectionalLight { eulerRotation: Qt.vector3d(25, -150, 0); brightness: 0.8 }

        Model {  // ground of the vehicle scene
            visible: bridge.scene === "powertrain"
            source: "#Rectangle"
            eulerRotation.x: -90
            position: Qt.vector3d(0, -62, 0)
            scale: Qt.vector3d(600, 600, 1)
            pickable: false
            materials: PrincipledMaterial { baseColor: bridge.theme.ground; roughness: 1.0; metalness: 0.0 }
        }

        // Recessed turntable and thin illuminated perimeter, in millimetres.
        Model {
            visible: bridge.scene === "powertrain" && bridge.quality !== "low"
            source: "#Cylinder"
            y: -35
            scale: Qt.vector3d(43, .42, 43)
            materials: PrincipledMaterial { baseColor: "#398295"; lighting: PrincipledMaterial.NoLighting }
        }
        Model {
            visible: bridge.scene === "powertrain" && bridge.quality !== "low"
            source: "#Cylinder"
            y: -29
            scale: Qt.vector3d(42.8, .58, 42.8)
            materials: PrincipledMaterial { baseColor: "#293949"; roughness: .56 }
        }
        Repeater3D {
            id: partRepeater
            model: bridge.parts
            delegate: Node {
                id: holder
                required property var modelData
                property string partKey: modelData.key
                objectName: "holder_" + partKey
                property bool isBody: modelData.group === "body"
                visible: root.shown(modelData.group, partKey)
                position: Qt.vector3d(modelData.origin[0] + modelData.explode[0] * bridge.explode,
                                      modelData.origin[1] + modelData.explode[1] * bridge.explode,
                                      modelData.origin[2] + modelData.explode[2] * bridge.explode)
                eulerRotation: modelData.spin === "" ? Qt.vector3d(0, 0, 0)
                             : (modelData.axis === "x" ? Qt.vector3d(root.angleFor(modelData.spin), 0, 0)
                                                        : Qt.vector3d(0, 0, root.angleFor(modelData.spin)))
                Model {
                    objectName: "part_" + holder.partKey
                    property string partKey: holder.partKey
                    geometry: bridge.geometry(holder.partKey)
                    pickable: !bridge.ghost[holder.modelData.group] && (!holder.isBody || bridge.bodyMode !== "transparent")
                    // the SOC column: its height is the battery SOC (core.battery via the playback)
                    scale: holder.partKey === "battery_soc" ? Qt.vector3d(1, Math.max(bridge.soc, 0.005), 1)
                                                            : Qt.vector3d(1, 1, 1)
                    materials: PrincipledMaterial {
                        property var look: bridge.materials[holder.modelData.material]
                        baseColor: root.inspection && bridge.selected === holder.partKey ? "#ffe85c" : look.color
                        clearcoatAmount: holder.modelData.material === "body_paint" ? 0.85 : 0
                        clearcoatRoughnessAmount: 0.14
                        metalness: look.metalness
                        roughness: look.roughness
                        opacity: bridge.ghost[holder.modelData.group] ? 0.16 : holder.isBody && bridge.bodyMode === "transparent" ? 0.14 : look.opacity
                        alphaMode: opacity < 1 ? PrincipledMaterial.Blend : PrincipledMaterial.Opaque
                        cullMode: opacity < 1 || holder.isBody ? Material.NoCulling : Material.BackFaceCulling
                        emissiveFactor: bridge.selected === holder.partKey ? (root.inspection ? Qt.vector3d(.55,.38,0) : Qt.vector3d(0.05, 0.42, 0.50))
                                                                           : holder.modelData.material === "headlamp" ? Qt.vector3d(.6, .95, 1) : Qt.vector3d(0, 0, 0)
                    }
                }
            }
        }

        Model {
            property string partKey: "field"
            geometry: bridge.overlay.surface || null
            pickable: visible
            visible: !!bridge.overlay.surface
            materials: PrincipledMaterial {
                lighting: PrincipledMaterial.NoLighting
                vertexColorsEnabled: true
                cullMode: Material.NoCulling
            }
        }
        Model {
            geometry: bridge.overlay.wire || null
            visible: !!bridge.overlay.wire
            materials: PrincipledMaterial { lighting: PrincipledMaterial.NoLighting; baseColor: "#354958" }
        }
        Model {
            visible: bridge.probe.length === 3
            position: visible ? Qt.vector3d(bridge.probe[0], bridge.probe[1], bridge.probe[2]) : Qt.vector3d(0,0,0)
            source: "#Sphere"
            scale: Qt.vector3d(.04, .04, .04)
            materials: PrincipledMaterial { lighting: PrincipledMaterial.NoLighting; baseColor: "#ffce53" }
        }
        Repeater3D {  // power-flow markers (powertrain scene, during playback)
            model: root.isolatedGroup !== "" || (bridge.bodyMode === "solid" && bridge.explode === 0) ? [] : bridge.particles
            delegate: Model {
                required property var modelData
                source: "#Sphere"
                pickable: false
                position: Qt.vector3d(modelData.pos[0], modelData.pos[1], modelData.pos[2])
                scale: Qt.vector3d(0.24, 0.24, 0.24)
                materials: PrincipledMaterial { baseColor: modelData.color; lighting: PrincipledMaterial.NoLighting }
            }
        }
    }

    OrbitCameraController {
        id: controller
        anchors.fill: parent
        origin: orbit
        camera: cam
        panEnabled: true
    }

    TapHandler {
        acceptedButtons: Qt.LeftButton
        onTapped: function(ep) {
            var r = view.pick(ep.position.x, ep.position.y)
            if (r.objectHit && r.objectHit.partKey === "field")
                bridge.probe_at(r.scenePosition.x, r.scenePosition.y)
            else bridge.pick(r.objectHit ? r.objectHit.partKey : "")
        }
    }

    // labels: projected anchors (re-evaluated when the camera, the view or the explosion changes)
    property real cameraTick: cam.scenePosition.x + cam.scenePosition.y + cam.scenePosition.z
                              + orbit.eulerRotation.x + orbit.eulerRotation.y + view.width + view.height
    Repeater {
        model: bridge.labels
        delegate: Item {
            id: tag
            required property var modelData
            property bool shown: ((bridge.labelsVisible && modelData.main) || bridge.selected === modelData.key)
                                 && root.shown(modelData.group, modelData.key)
                                 && (bridge.scene !== "powertrain" || bridge.bodyMode !== "solid"
                                     || modelData.group === "body" || bridge.selected === modelData.key)
            property vector3d at: {
                root.cameraTick
                return view.mapFrom3DScene(Qt.vector3d(modelData.anchor[0] + modelData.explode[0] * bridge.explode,
                                                       modelData.anchor[1] + modelData.explode[1] * bridge.explode,
                                                       modelData.anchor[2] + modelData.explode[2] * bridge.explode))
            }
            visible: shown && at.z > 0 && at.x > 0 && at.y > 0 && at.x < root.width && at.y < root.height
            x: at.x
            y: at.y
            Rectangle { width: 6; height: 6; radius: 3; x: -3; y: -3; color: bridge.theme.accent }
            Rectangle {
                x: 8; y: -box.height - 4
                width: box.width + 12; height: box.height + 6
                radius: 3
                color: bridge.theme.card
                opacity: 0.92
                border.width: 1
                border.color: bridge.selected === tag.modelData.key ? bridge.theme.accent : bridge.theme.border
                Text {
                    id: box
                    x: 6; y: 3
                    text: tag.modelData.text
                    color: bridge.theme.text
                    font.pixelSize: 11
                    font.bold: bridge.selected === tag.modelData.key
                }
            }
        }
    }

    Connections {
        target: bridge
        function onCameraRequested(preset) { root.setView(preset) }
        function onPartsChanged() { if (bridge.scene !== "studio") root.setView("iso") }
    }
    Component.onCompleted: setView("iso")
}
