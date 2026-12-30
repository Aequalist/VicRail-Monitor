import QtQuick
import org.kde.plasma.plasmoid

PlasmoidItem {
	id: root

	property var trainData: ({})
	property bool dataAvailable: false


	function refreshData() {
		console.log("Refreshing train data...")


		var request = new XMLHttpRequest()


		request.onreadystatechange = function() {
			console.log("Request state:", request.readyState,
			"Status:", request.status)


			if (request.readyState === XMLHttpRequest.DONE) {
				if (request.status === 200) {
					console.log("Response length:", request.responseText.length)
					console.log("Response preview:", request.responseText.substring(0, 100))
					try {
						root.trainData = JSON.parse(request.responseText)
						root.dataAvailable = true
						console.log("Loaded", root.trainData.train_count, "trains")
					} catch (error) {
						console.error("Failed to parse train data:", error)
					}
				} else {
					console.warn("Train data request failed:", request.status)
				}
			}
		}

		request.onerror = function() {
			console.error("Network error while fetching train data")
		}


		request.open("GET", "http://127.0.0.1:8765/trains.json")
		request.send()
	}


	Timer {
		interval: 15000
		running: true
		repeat: true
		triggeredOnStart: true
		onTriggered: root.refreshData()
	}

    Plasmoid.title: "VicRail Monitor"

    preferredRepresentation: Plasmoid.fullRepresentation

    fullRepresentation: Item {
        implicitWidth: 320
        implicitHeight: 220

        Rectangle {
            anchors.fill: parent
            radius: 8
            color: "#dd15151d"
            border.color: "#554b4268"
            border.width: 1

            Column {
                anchors.fill: parent
                anchors.margins: 16
                spacing: 12

                Text {
                    text: "VICRAIL MONITOR"
                    color: "#d8d0e8"
                    font.bold: true
                    font.pixelSize: 14
                }

                Rectangle {
                    width: parent.width
                    height: 1
                    color: "#554b4268"
                }

                Text {
			text: root.dataAvailable && root.trainData.feeds
			? (root.trainData.feeds.metro ? "METRO       ● ONLINE" : "METRO       ● OFFLINE")
        		: "METRO       ● WAITING"
                    color: "#80d8a0"
                    font.pixelSize: 12
                }

                Text {
			text: root.dataAvailable && root.trainData.feeds
			? (root.trainData.feeds.vline ? "V/LINE      ● ONLINE" : "V/LINE       ● OFFLINE")
       			 : "V/LINE          ● WAITING"
                    color: "#80d8a0"
                    font.pixelSize: 12
                }

                Item {
                    height: 4
                    width: 1
                }

                Text {
			text: root.dataAvailable ? root.trainData.train_count + " TRAINS DETECTED" : "WAITING FOR DATA..."
                    color: "#ffffff"
                    font.pixelSize: 18
                    font.bold: true
                }

                Text {
                    text: "Waiting for live data..."
                    color: "#888895"
                    font.pixelSize: 11
                }
            }
        }
    }
}
