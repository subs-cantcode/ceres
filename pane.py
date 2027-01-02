import math

from themes import CURRENT
from PySide6.QtCore import Qt, QUrl, QSize, QRectF, QPointF, Signal, QTimer, QEvent, QMimeData
from PySide6.QtGui import (
    QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF, QDrag
)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QToolButton,
    QStackedWidget, QPushButton, QMenu, QFileDialog
)
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView

from providers import is_allowed_url, is_auth_url, is_popup_url

SLEEP_MS = 5 * 60 * 1000


def make_icon(kind, color):
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(color, 5.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "close":
        p.drawLine(QPointF(18, 18), QPointF(46, 46))
        p.drawLine(QPointF(46, 18), QPointF(18, 46))
    elif kind == "maximize":
        for x, y, dx, dy in (
            (18, 18, 1, 1), (46, 18, -1, 1),
            (18, 46, 1, -1), (46, 46, -1, -1),
        ):
            p.drawLine(QPointF(x, y), QPointF(x + 9 * dx, y))
            p.drawLine(QPointF(x, y), QPointF(x, y + 9 * dy))
    elif kind == "menu":
        for y in (20, 32, 44):
            p.drawLine(QPointF(16, y), QPointF(48, y))
    elif kind == "reload":
        p.drawArc(QRectF(17, 17, 30, 30), 40 * 16, 270 * 16)
        th = math.radians(40)
        px = 32 + 15 * math.cos(th)
        py = 32 - 15 * math.sin(th)
        tx, ty = math.sin(th), math.cos(th)
        nx, ny = -ty, tx
        tip = QPointF(px + 7 * tx, py + 7 * ty)
        b1 = QPointF(px - 2 * tx + 5 * nx, py - 2 * ty + 5 * ny)
        b2 = QPointF(px - 2 * tx - 5 * nx, py - 2 * ty - 5 * ny)
        p.setBrush(color)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygonF([tip, b1, b2]))
    
    elif kind == "settings":
        p.drawEllipse(QRectF(21, 21, 22, 22))
        p.drawEllipse(QRectF(27, 27, 10, 10))
        for i in range(8):
            ang = math.radians(i * 45)
            p.drawLine(
                QPointF(32 + 14 * math.cos(ang), 32 + 14 * math.sin(ang)),
                QPointF(32 + 19 * math.cos(ang), 32 + 19 * math.sin(ang)),
            ) 

    p.end()
    return QIcon(pix)


class IconButton(QToolButton):
    def __init__(self, kind, tooltip, icon_size=15, button_size=24, parent=None):
        
        super().__init__(parent)
        self._kind = kind
        self.setFixedSize(button_size, button_size)
        self.setIconSize(QSize(icon_size, icon_size))
        self.setToolTip(tooltip)
        self.setAutoRaise(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hover = False
        self._paint_icon()

    def _paint_icon(self):
        color = QColor(CURRENT["text"]) if self._hover else QColor(CURRENT["muted"])
        self.setIcon(make_icon(self._kind, color))

    def enterEvent(self, event):
        self._hover = True
        self._paint_icon()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self._paint_icon()
        super().leaveEvent(event)


class ProviderPage(QWebEnginePage):
    external_link_requested = Signal(str)
    login_popup_requested = Signal(object)

    def __init__(self, provider, profile, parent=None, login_popup=False):
        super().__init__(profile, parent)
        self.provider = provider
        self.login_popup = login_popup
        self.permissionRequested.connect(self._on_permission_requested)
        self.newWindowRequested.connect(self._on_new_window_requested)
        try:
            self.settings().setAttribute(
                QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard,
                False,
            )
        except Exception:
            pass

    def _on_permission_requested(self, permission):
        try:
            ptype = permission.permissionType()
            origin = permission.origin().toString()
            print(f"Permission denied: {ptype} ({origin})", flush=True)
        except Exception:
            pass
        try:
            permission.deny()
        except Exception:
            pass

    def _on_new_window_requested(self, request):
        url = request.requestedUrl().toString()
        if is_popup_url(self.provider, url, broad_auth=self.login_popup):
            self.login_popup_requested.emit(request)
        else:
            self.external_link_requested.emit(url)

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        url_str = url.toString()
        if (
            url_str.startswith("about:")
            or url_str.startswith("chrome-error:")
            or url_str.startswith("data:")
        ):
            return True
        if not is_main_frame:
            return super().acceptNavigationRequest(url, nav_type, is_main_frame)

        clicked = nav_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked
        broad_auth = self.login_popup or not clicked

        if is_allowed_url(self.provider, url_str) or is_auth_url(url_str, broad=broad_auth):
            return super().acceptNavigationRequest(url, nav_type, is_main_frame)

        self.external_link_requested.emit(url_str)
        return False

    def chooseFiles(self, mode, old_files, accepted_types):
        print("Upload blocked", flush=True)
        return []


class ImageSaveWebEngineView(QWebEngineView):
    """A web view that offers 'Save image as…' when an image is right-clicked.

    The image URL under the cursor is read from the page with a small snippet
    of JavaScript, then handed off to Pane so it can be downloaded to disk.
    """
    save_image_requested = Signal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context_menu_open = False

    def contextMenuEvent(self, event):
        if self._context_menu_open:
            event.accept()
            return
        pos = event.pos()
        self._context_menu_open = True
        script = (
            "(function() {"
            "  var el = document.elementFromPoint(%d, %d);"
            "  var img = null;"
            "  if (el) {"
            "    if (typeof el.closest === 'function') img = el.closest('img');"
            "    if (!img && el.tagName === 'IMG') img = el;"
            "  }"
            "  return img && img.src ? String(img.src) : '';"
            "})()" % (pos.x(), pos.y())
        )
        # The page lookup is async, so the menu is built in the callback.
        self.page().runJavaScript(
            script, lambda src, p=pos: self._handle_image_src(src, p)
        )
        event.accept()

    def _handle_image_src(self, src, pos):
        try:
            if not (src and isinstance(src, str) and src.strip()):
                return
            url = QUrl(src)
            if not url.isValid():
                return
            menu = QMenu(self)
            action = menu.addAction("Save image as\u2026")
            global_pos = self.mapToGlobal(pos)
            chosen = menu.exec(global_pos)
            if chosen is action:
                self.save_image_requested.emit(url)
        finally:
            self._context_menu_open = False


class Pane(QWidget):
    close_requested = Signal(str)
    maximize_requested = Signal(str)
    url_changed = Signal(str, str)
    external_link_requested = Signal(str)
    login_popup_requested = Signal(object)
    swap_requested = Signal(str, str)

    def __init__(self, provider, profile, start_url=None, parent=None):
        super().__init__(parent)
        self.setObjectName("pane")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty("active", False)

        self.provider = provider
        self.pid = provider["id"]
        self.loaded_once = False
        self.start_url = start_url or provider["url"]
        self.last_url = self.start_url
        self.sleeping = False
        self._shutting_down = False

        self.sleep_timer = QTimer(self)
        self.sleep_timer.setSingleShot(True)
        self.sleep_timer.setInterval(SLEEP_MS)
        self.sleep_timer.timeout.connect(self._enter_sleep)

        root = QVBoxLayout(self)
        root.setContentsMargins(5, 5, 5, 5)
        root.setSpacing(4)

        header = QWidget()
        header.setObjectName("paneHeader")
        header.setFixedHeight(30)
        self._header = header
        header.installEventFilter(self)
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._header_menu)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 0, 4, 0)
        header_layout.setSpacing(2)
        self.drag_origin = None
        self.setAcceptDrops(True)

        name = QLabel(provider["name"])
        name.setObjectName("paneTitle")
        name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        header_layout.addWidget(name)
        header_layout.addStretch(1)

        reload_btn = IconButton("reload", "Reload")
        reload_btn.clicked.connect(self.reload)
        header_layout.addWidget(reload_btn)

        maximize_btn = IconButton("maximize", "Maximize / restore")
        maximize_btn.clicked.connect(
            lambda: self.maximize_requested.emit(self.pid)
        )
        header_layout.addWidget(maximize_btn)

        close_btn = IconButton("close", "Close")
        close_btn.clicked.connect(
            lambda: self.close_requested.emit(self.pid)
        )
        header_layout.addWidget(close_btn)

        root.addWidget(header)

        self.stack = QStackedWidget()

        self.loading_page = QWidget()
        load_layout = QVBoxLayout(self.loading_page)
        load_layout.addStretch(1)
        self.loading_label = QLabel(f"Loading {provider['name']}…")
        self.loading_label.setObjectName("loadingLabel")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        load_layout.addWidget(self.loading_label)
        load_layout.addStretch(1)
        self.stack.addWidget(self.loading_page)

        self.view = ImageSaveWebEngineView()
        self.view.setAcceptDrops(False)
        self.page = ProviderPage(provider, profile, self.view)
        self.view.setPage(self.page)
        self.view.save_image_requested.connect(self._save_image)
        self.stack.addWidget(self.view)

        self.page.profile().downloadRequested.connect(self._on_download_requested)

        self.error_page = QWidget()
        err = QVBoxLayout(self.error_page)
        err.addStretch(1)
        self.error_label = QLabel()
        self.error_label.setObjectName("errorLabel")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        err.addWidget(self.error_label)
        retry_btn = QPushButton("Retry")
        retry_btn.clicked.connect(self.retry)
        err.addWidget(retry_btn, 0, Qt.AlignmentFlag.AlignCenter)
        err.addStretch(1)
        self.stack.addWidget(self.error_page)

        root.addWidget(self.stack, 1)

        self.stack.setCurrentWidget(self.loading_page)
        self.view.loadStarted.connect(self._on_load_started)
        self.view.loadFinished.connect(self._on_load_finished)
        self.view.urlChanged.connect(self._on_url_changed)
        self.page.external_link_requested.connect(
            self.external_link_requested.emit
        )
        self.page.login_popup_requested.connect(
            self.login_popup_requested.emit
        )
        self.view.setUrl(QUrl(self.start_url))

    def showEvent(self, event):
        super().showEvent(event)
        self.sleep_timer.stop()
        if self.sleeping:
            self._wake()

    def hideEvent(self, event):
        super().hideEvent(event)
        if self._shutting_down or self.sleeping:
            return
        if not self.sleep_timer.isActive():
            self.sleep_timer.start()

    def eventFilter(self, obj, event):
        if obj is self._header:
            etype = event.type()
            if (
                etype == QEvent.Type.MouseButtonDblClick
                and event.button() == Qt.MouseButton.LeftButton
            ):
                self.maximize_requested.emit(self.pid)
                return True
            if (
                etype == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton
            ):
                self._drag_origin = event.position().toPoint()
            elif etype == QEvent.Type.MouseMove and self._drag_origin is not None:
                if event.buttons() & Qt.MouseButton.LeftButton:
                    delta = event.position().toPoint() - self._drag_origin
                    if delta.manhattanLength() >= 12:
                        self._start_drag()
            elif etype == QEvent.Type.MouseButtonRelease:
                self._drag_origin = None
        return super().eventFilter(obj, event)

    def _start_drag(self):
        self._drag_origin = None
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData("application/x-ceres-pane", self.pid.encode("utf-8"))
        drag.setMimeData(mime)
        pix = self._header.grab()
        drag.setPixmap(pix)
        drag.setHotSpot(pix.rect().center())
        drag.exec(Qt.DropAction.MoveAction)

    @staticmethod
    def _drag_pid(mime):
        if not mime.hasFormat("application/x-podagc-pane"):
            return None
        data = bytes(mime.data("application/x-podagc-pane")).decode("utf-8", "ignore")
        return data or None

    def dragEnterEvent(self, event):
        pid = self._drag_pid(event.mimeData())
        if pid and pid != self.pid:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        pid = self._drag_pid(event.mimeData())
        if pid and pid != self.pid:
            self.swap_requested.emit(pid, self.pid)
            event.acceptProposedAction()
        else:
            event.ignore()

    def _header_menu(self, pos):
        menu = QMenu(self)
        reload_action = menu.addAction("Reload")
        max_action = menu.addAction("Maximize / restore")
        close_action = menu.addAction("Close")
        chosen = menu.exec(self._header.mapToGlobal(pos))
        if chosen is reload_action:
            self.reload()
        elif chosen is max_action:
            self.maximize_requested.emit(self.pid)
        elif chosen is close_action:
            self.close_requested.emit(self.pid)

    def shutdown(self):
        self._shutting_down = True
        self.sleep_timer.stop()
        try:
            self.view.stop()
            self.view.deleteLater()
        except RuntimeError:
            pass

    def reload(self):
        if self.stack.currentWidget() is self.error_page:
            self.loaded_once = False
            self.stack.setCurrentWidget(self.loading_page)
        self.view.reload()

    def retry(self):
        self.loaded_once = False
        self.stack.setCurrentWidget(self.loading_page)
        self.view.reload()

    def _save_image(self, url):
        if not url or not url.isValid():
            return
        # downloadRequested is handled by _on_download_requested, which lets
        # the user pick where to save the file.
        self.page.download(url)

    def _on_download_requested(self, download):
        suggested = download.suggestedFileName() or "image.png"
        directory = download.downloadDirectory() or ""
        default = directory + "/" + suggested if directory else suggested
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save image",
            default,
            "Images (*.png *.jpg *.jpeg *.webp *.gif);;All files (*)",
        )
        if path:
            download.setDownloadFileName(path)
            download.accept()
        else:
            download.cancel()

    def _on_url_changed(self, url):
        text = url.toString()
        if text and text != "about:blank" and is_allowed_url(self.provider, text):
            self.last_url = text
        self.url_changed.emit(self.pid, text)

    def _on_load_started(self):
        if not self.loaded_once:
            self.stack.setCurrentWidget(self.loading_page)

    def _on_load_finished(self, ok):
        if ok:
            self.loaded_once = True
            self.stack.setCurrentWidget(self.view)
        else:
            self.error_label.setText(
                "Could not load:\n" + self.view.url().toString()
            )
            self.stack.setCurrentWidget(self.error_page)

    def _enter_sleep(self):
        if self._shutting_down or self.isVisible() or self.sleeping:
            return
        url = self.view.url().toString()
        if url and url != "about:blank" and is_allowed_url(self.provider, url):
            self.last_url = url
        try:
            self.page.setLifecycleState(
                QWebEnginePage.LifecycleState.Discarded
            )
        except (RuntimeError, AttributeError) as exc:
            print(f"Sleep: could not discard {self.pid}: {exc}", flush=True)
            return
        self.sleeping = True
        print(f"Sleep: {self.pid} discarded", flush=True)

    def _wake(self):
        if not self.sleeping:
            return
        self.sleeping = False
        self.loaded_once = False
        self.stack.setCurrentWidget(self.loading_page)
        try:
            self.page.setLifecycleState(QWebEnginePage.LifecycleState.Active)
        except (RuntimeError, AttributeError):
            pass
        print(f"Wake: {self.pid}", flush=True)
        self.view.setUrl(QUrl(self.last_url))