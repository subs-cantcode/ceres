from PySide6.QtCore import Qt, QUrl, Signal, QCoreApplication, QEvent
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget,
    QApplication
)
from PySide6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineProfile, QWebEngineSettings
)
from PySide6.QtWebEngineWidgets import QWebEngineView

from pane import IconButton, ProviderPage


class OverlayPage(QWebEnginePage):
    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)
        self.permissionRequested.connect(self._deny_permission)
        self.newWindowRequested.connect(self._on_new_window)
        try:
            self.settings().setAttribute(
                QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard,
                False,
            )
        except Exception:
            pass

    def _deny_permission(self, permission):
        try:
            permission.deny()
        except Exception:
            pass

    def chooseFiles(self, mode, old_files, accepted_types):
        return []

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        scheme = url.scheme()
        if scheme in ("http", "https", "about", "data", "chrome-error"):
            return super().acceptNavigationRequest(url, nav_type, is_main_frame)
        return False

    def _on_new_window(self, request):
        url = request.requestedUrl()
        if url.isValid():
            self.setUrl(url)


class LinkOverlay(QDialog):

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        super().keyPressEvent(event)

    def __init__(self, url, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowTitle("External link")
        self.resize(960, 720)
        self._url = url
        self._cleaned = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header.setObjectName("paneHeader")
        header.setFixedHeight(30)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(10, 0, 4, 0)
        hl.setSpacing(4)

        title = QLabel("External link")
        title.setObjectName("paneTitle")
        hl.addWidget(title)
        hl.addStretch(1)

        open_btn = QPushButton("Open in browser")
        open_btn.clicked.connect(self._open_in_browser)
        hl.addWidget(open_btn)

        close_btn = IconButton("close", "Close")
        close_btn.clicked.connect(self.close)
        hl.addWidget(close_btn)

        root.addWidget(header)

        self.profile = QWebEngineProfile(self)
        self.profile.downloadRequested.connect(self._on_download)

        self.view = QWebEngineView(self)
        self.page = OverlayPage(self.profile, self.view)
        self.view.setPage(self.page)
        root.addWidget(self.view, 1)

        self.view.setUrl(QUrl(url))

    def _open_in_browser(self):
        url = self.view.url()
        if not url.isValid() or url.toString() in ("", "about:blank"):
            url = QUrl(self._url)
        QDesktopServices.openUrl(url)

    def _on_download(self, download):
        try:
            print(
                f"Download blocked: {download.url().toString()}",
                flush=True,
            )
        except Exception:
            print("Download blocked", flush=True)
        download.cancel()

    def _cleanup(self):
        if self._cleaned:
            return
        self._cleaned = True
        try:
            self.view.stop()
        except RuntimeError:
            pass
        try:
            self.view.deleteLater()
        except RuntimeError:
            pass
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QApplication.processEvents()
        try:
            self.profile.deleteLater()
        except RuntimeError:
            pass
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QApplication.processEvents()

    def closeEvent(self, event):
        self._cleanup()
        super().closeEvent(event)


class LoginPopup(QDialog):
    login_popup_requested = Signal(object)
    external_link_requested = Signal(str)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        super().keyPressEvent(event)

    def __init__(self, provider, profile, request, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowTitle(f"Login — {provider['name']}")
        self.resize(520, 680)
        self._cleaned = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header.setObjectName("paneHeader")
        header.setFixedHeight(30)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(10, 0, 4, 0)
        hl.setSpacing(4)

        title = QLabel(f"{provider['name']} login")
        title.setObjectName("paneTitle")
        hl.addWidget(title)
        hl.addStretch(1)

        close_btn = IconButton("close", "Close")
        close_btn.clicked.connect(self.close)
        hl.addWidget(close_btn)

        root.addWidget(header)

        self.view = QWebEngineView(self)
        self.page = ProviderPage(provider, profile, self.view, login_popup=True)
        self.view.setPage(self.page)
        root.addWidget(self.view, 1)

        self.page.windowCloseRequested.connect(self.close)
        self.page.login_popup_requested.connect(
            self.login_popup_requested.emit
        )
        self.page.external_link_requested.connect(
            self.external_link_requested.emit
        )

        try:
            request.openIn(self.page)
        except Exception as exc:
            print(f"Popup: openIn failed: {exc}", flush=True)
            self.page.setUrl(request.requestedUrl())

    def _cleanup(self):
        if self._cleaned:
            return
        self._cleaned = True
        try:
            self.view.stop()
        except RuntimeError:
            pass
        try:
            self.view.deleteLater()
        except RuntimeError:
            pass
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QApplication.processEvents()

    def closeEvent(self, event):
        self._cleanup()
        super().closeEvent(event)