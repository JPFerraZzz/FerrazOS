import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    Slide {
        Image { source: "slide.png"; anchors.fill: parent; fillMode: Image.PreserveAspectCrop }
        Text {
            anchors.left: parent.left; anchors.leftMargin: 48; anchors.bottom: parent.bottom; anchors.bottomMargin: 44
            color: "#ffffff"; font.pixelSize: 26; font.bold: true; font.family: "Syne"; font.capitalization: Font.AllUppercase
            text: "A instalar o FerrazOS"
        }
    }
    function onActivate() {}
    function onLeave() {}
}
