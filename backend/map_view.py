from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings


def main():
    app = QApplication([])

    window = QMainWindow()
    window.setWindowTitle("VicRail Monitor - MapLibre Test")
    window.resize(1100, 800)
    
    view = QWebEngineView()
    view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
            True,
    )
    view.load(QUrl("http://127.0.0.1:8765/"))
    view.loadFinished.connect(
            lambda ok: print(f"[WebView] Page loaded: {ok}")
    )

    window.setCentralWidget(view)
    window.show()

    app.exec()


if __name__ == "__main__":
    main()
