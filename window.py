from re import S
from PySide6.QtCore import Qt, Signal, QTimer, QCoreApplication, QEvent, QPoint
from PySide6.QtGui import QKeySequence, QShortcut, QColor
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QHBoxLayout, QLabel, QMainWindow,
    QRadioButton, QSplitter, QStackedWidget, QVBoxLayout, QWidget, QGraphicsDropShadowEffect
)

from overlay import LinkOverlay, LoginPopup
from pane import IconButton, Pane
from providers import PROVIDERS, is_allowed_url
from state import normalize_state, save_state
from themes import PALETTES, apply_theme

POPUP_MARGIN = 10  # transparent margin around popup card, for the shadow

class PickerDialog(QDialog):
    toggled = Signal(list)

    def __init__(self, providers, selection, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Providers")
        self.setWindowFlags(
            Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(False)
        self.setMinimumWidth(250)
        self.boxes = {}
        self._syncing = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(
            POPUP_MARGIN, POPUP_MARGIN, POPUP_MARGIN, POPUP_MARGIN
        )
        outer.setSpacing(0)

        card = QWidget()
        card.setObjectName("popupCard")
        outer.addWidget(card)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 150))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(2)

        title = QLabel("Providers")
        title.setObjectName("popupTitle")
        layout.addWidget(title)

        for provider in providers:
            box = QCheckBox(provider["name"])
            box.setChecked(provider["id"] in selection)
            box.toggled.connect(self._emit)
            layout.addWidget(box)
            self.boxes[provider["id"]] = box

    def _emit(self):
        if self._syncing:
            return
        ids = [pid for pid, box in self.boxes.items() if box.isChecked()]
        self.toggled.emit(ids)

    def sync(self, selection):
        self._syncing = True
        for pid, box in self.boxes.items():
            box.setChecked(pid in selection)
        self._syncing = False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        super().keyPressEvent(event)


class PaletteDialog(QDialog):
    palette_selected = Signal(str)

    def __init__(self, current, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Palette")
        self.setWindowFlags(
            Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(False)
        self.setMinimumWidth(230)
        self.buttons = {}
        self._syncing = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(
            POPUP_MARGIN, POPUP_MARGIN, POPUP_MARGIN, POPUP_MARGIN
        )
        outer.setSpacing(0)

        card = QWidget()
        card.setObjectName("popupCard")
        outer.addWidget(card)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 150))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(2)

        title = QLabel("Palette")
        title.setObjectName("popupTitle")
        layout.addWidget(title)

        for name in PALETTES:
            radio = QRadioButton(name)
            radio.setChecked(name == current)
            radio.toggled.connect(
                lambda checked, n=name: self._emit(n, checked)
            )
            layout.addWidget(radio)
            self.buttons[name] = radio

    def _emit(self, name, checked):
        if self._syncing or not checked:
            return
        self.palette_selected.emit(name)

    def sync(self, current):
        self._syncing = True
        for name, radio in self.buttons.items():
            radio.setChecked(name == current)
        self._syncing = False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        super().keyPressEvent(event)


class MainWindow(QMainWindow):
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            closed = False
            if self.picker is not None and self.picker.isVisible():
                self.picker.close()
                closed = True
            if self.palette_dialog is not None and self.palette_dialog.isVisible():
                self.palette_dialog.close()
                closed = True
            for dlg in list(self._dialogs):
                try:
                    if dlg.isVisible():
                        dlg.close()
                        closed = True
                except RuntimeError:
                    pass
            if closed:
                event.accept()
                return
        super().keyPressEvent(event)

    def __init__(self, profiles, initial_state=None):
        super().__init__()
        self.profiles = profiles
        self._initializing = True
        self.initial_state = normalize_state(initial_state or {})
        self.providers = PROVIDERS
        self.by_id = {p["id"]: p for p in self.providers}
        self.panes = {}
        self.selection = list(self.initial_state["open"])
        self.maximized_id = None
        self.active_pid = None
        self.picker = None
        self.palette_dialog = None
        self.palette_name = self.initial_state["palette"]
        self._saved_sizes = dict(self.initial_state["splitters"])
        self.current_urls = dict(self.initial_state["urls"])
        self._dialogs = set()

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(300)
        self._save_timer.timeout.connect(self._flush_save)

        self.setWindowTitle("Ceres")
        self._build_ui()
        self._connect_splitters()
        self._setup_shortcuts()

        w, h = self.initial_state["window"]
        self.resize(w, h)

        app = QApplication.instance()
        if app is not None:
            app.focusChanged.connect(self._on_focus_changed)

        self._apply_layout(equalize=False, restore_sizes=True)
        self._initializing = False

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        central.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(48)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(7, 7, 7, 7)
        side_layout.setSpacing(4)

        self.menu_btn = IconButton("menu", "Providers", icon_size=18, button_size=34)
        self.menu_btn.clicked.connect(self.open_picker)
        side_layout.addWidget(self.menu_btn)

        self.palette_btn = IconButton("settings", "Palette", icon_size=18, button_size=34)
        self.palette_btn.clicked.connect(self.open_palette_picker)
        side_layout.addWidget(self.palette_btn)

        side_layout.addStretch(1)
        row.addWidget(sidebar)

        self.content = QWidget()
        self.content.setObjectName("content")
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(4, 4, 4, 4)
        self.content_layout.setSpacing(0)

        self.root_stack = QStackedWidget()

        self.empty_page = QLabel("Pick an AI from the sidebar")
        self.empty_page.setObjectName("emptyLabel")
        self.empty_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.root_stack.addWidget(self.empty_page)

        self.h_splitter = self._make_splitter(Qt.Orientation.Horizontal)
        self.root_stack.addWidget(self.h_splitter)

        self.v_splitter = self._make_splitter(Qt.Orientation.Vertical)
        self.top_splitter = self._make_splitter(Qt.Orientation.Horizontal)
        self.bottom_splitter = self._make_splitter(Qt.Orientation.Horizontal)
        self.v_splitter.addWidget(self.top_splitter)
        self.v_splitter.addWidget(self.bottom_splitter)
        self.root_stack.addWidget(self.v_splitter)

        self.root_stack.setCurrentWidget(self.empty_page)
        self.content_layout.addWidget(self.root_stack)
        row.addWidget(self.content, 1)

        self.setCentralWidget(central)

    @staticmethod
    def _make_splitter(orientation):
        splitter = QSplitter(orientation)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)
        return splitter

    def _connect_splitters(self):
        for splitter in (
            self.h_splitter,
            self.top_splitter,
            self.bottom_splitter,
            self.v_splitter,
        ):
            splitter.splitterMoved.connect(self._on_layout_changed)

    def _add_shortcut(self, sequence, handler, app_wide=False):
        sc = QShortcut(QKeySequence(sequence), self)
        if app_wide:
            sc.setContext(Qt.ShortcutContext.ApplicationShortcut)
        sc.activated.connect(handler)
        return sc

    def _setup_shortcuts(self):
        self._add_shortcut("Ctrl+Q", self.close, app_wide=True)
        self._add_shortcut("Ctrl+B", self.open_picker)
        self._add_shortcut("Ctrl+M", self.maximize_active)
        self._add_shortcut("Ctrl+R", self.reload_active)
        for i in range(4):
            self._add_shortcut(
                f"Ctrl+{i + 1}",
                lambda idx=i: self.focus_pane_index(idx),
            )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._initializing:
            self._schedule_save()

    def _on_layout_changed(self, *args):
        if not self._initializing:
            self._schedule_save()

    def _schedule_save(self):
        if self._initializing:
            return
        self._save_timer.start()

    def _collect_state(self):
        ids = list(self.selection)

        urls = {}
        for pid, url in self.current_urls.items():
            provider = self.by_id.get(pid)
            if provider is not None and is_allowed_url(provider, url):
                urls[pid] = url

        splitters = {}
        n = len(ids)
        if self.maximized_id:
            source = self._saved_sizes
            if n == 4:
                for key in ("top", "bottom", "v"):
                    sizes = source.get(key)
                    if sizes:
                        splitters[key] = list(sizes)
            elif n in (2, 3):
                sizes = source.get("h")
                if sizes:
                    splitters["h"] = list(sizes)
        else:
            if n == 4:
                splitters["top"] = self.top_splitter.sizes()
                splitters["bottom"] = self.bottom_splitter.sizes()
                splitters["v"] = self.v_splitter.sizes()
            elif n in (2, 3):
                splitters["h"] = self.h_splitter.sizes()

        return {
            "version": 1,
            "open": ids,
            "urls": urls,
            "splitters": splitters,
            "window": [self.width(), self.height()],
            "palette": self.palette_name,
        }

    def _flush_save(self):
        if self._initializing:
            return
        if self._save_timer.isActive():
            self._save_timer.stop()
        try:
            save_state(self._collect_state())
        except OSError as exc:
            print(f"State: could not save: {exc}", flush=True)

    def closeEvent(self, event):
        self._save_timer.stop()
        self._flush_save()

        for dlg in (self.picker, self.palette_dialog):
            if dlg is not None:
                try:
                    dlg.close()
                except RuntimeError:
                    pass

        for dialog in list(self._dialogs):
            try:
                dialog.close()
            except RuntimeError:
                pass
        self._dialogs.clear()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QApplication.processEvents()

        for pane in list(self.panes.values()):
            pane.shutdown()
        self.panes.clear()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QApplication.processEvents()

        self.profiles.shutdown()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QApplication.processEvents()

        super().closeEvent(event)

    def _popup_pos(self, btn):
        desired = btn.mapToGlobal(QPoint(btn.width() + 8, 0))
        return QPoint(desired.x() - POPUP_MARGIN, desired.y() - POPUP_MARGIN)

    def open_picker(self):
        if self.picker is not None and self.picker.isVisible():
            self.picker.close()
            return
        if self.picker is None:
            self.picker = PickerDialog(self.providers, self.selection, self)
            self.picker.toggled.connect(self.set_selection)
        self.picker.sync(self.selection)
        self.picker.adjustSize()
        self.picker.move(self._popup_pos(self.menu_btn))
        self.picker.show()

    def open_palette_picker(self):
        if self.palette_dialog is not None and self.palette_dialog.isVisible():
            self.palette_dialog.close()
            return
        if self.palette_dialog is None:
            self.palette_dialog = PaletteDialog(self.palette_name, self)
            self.palette_dialog.palette_selected.connect(self.set_palette)
        self.palette_dialog.sync(self.palette_name)
        self.palette_dialog.adjustSize()
        self.palette_dialog.move(self._popup_pos(self.palette_btn))
        self.palette_dialog.show()

    def set_palette(self, name):
        if name == self.palette_name or name not in PALETTES:
            return
        self.palette_name = name
        app = QApplication.instance()
        if app is not None:
            apply_theme(app, name)
        for btn in self.findChildren(IconButton):
            btn._paint_icon()
        self._schedule_save()

    def set_selection(self, ids):
        wanted = set(ids)
        ordered = [pid for pid in self.selection if pid in wanted]
        for p in self.providers:
            if p["id"] in wanted and p["id"] not in ordered:
                ordered.append(p["id"])
        if ordered == self.selection:
            return
        self.selection = ordered
        self.maximized_id = None
        self._saved_sizes = {}
        self._apply_layout(equalize=True)
        if self.picker is not None:
            self.picker.sync(self.selection)
        self._schedule_save()

    def close_pane(self, pid):
        self.set_selection([x for x in self.selection if x != pid])

    def toggle_maximize(self, pid):
        if pid not in self.selection or len(self.selection) <= 1:
            return
        if self.maximized_id == pid:
            self.maximized_id = None
            self._apply_layout(equalize=False, restore_sizes=True)
        else:
            if self.maximized_id is None:
                self._save_sizes()
            self.maximized_id = pid
            self._apply_layout(equalize=False)
        self._schedule_save()
    
    def swap_panes(self, a, b):
        if a == b or a not in self.selection or b not in self.selection:
            return
        self._save_sizes()
        i = self.selection.index(a)
        j = self.selection.index(b)
        self.selection[i], self.selection[j] = self.selection[j], self.selection[i]
        self._apply_layout(equalize=False, restore_sizes=True)
        self._schedule_save()

    def _visible_ids(self):
        if self.maximized_id:
            return [self.maximized_id]
        return list(self.selection)

    def focus_pane_index(self, index):
        visible = self._visible_ids()
        if 0 <= index < len(visible):
            pid = visible[index]
            pane = self.panes.get(pid)
            if pane is not None:
                pane.view.setFocus()
                self.active_pid = pid
                self._update_active()

    def maximize_active(self):
        if self.active_pid in self.selection:
            self.toggle_maximize(self.active_pid)

    def reload_active(self):
        pane = self.panes.get(self.active_pid)
        if pane is not None:
            pane.reload()

    def _save_sizes(self):
        self._saved_sizes = {
            "h": self.h_splitter.sizes(),
            "top": self.top_splitter.sizes(),
            "bottom": self.bottom_splitter.sizes(),
            "v": self.v_splitter.sizes(),
        }

    def _restore_sizes(self):
        if not self._saved_sizes:
            return
        if len(self.selection) == 4:
            for key, splitter in (
                ("top", self.top_splitter),
                ("bottom", self.bottom_splitter),
                ("v", self.v_splitter),
            ):
                sizes = self._saved_sizes.get(key)
                if sizes and len(sizes) == splitter.count():
                    splitter.setSizes(sizes)
        elif len(self.selection) in (2, 3):
            sizes = self._saved_sizes.get("h")
            if sizes and len(sizes) == self.h_splitter.count():
                self.h_splitter.setSizes(sizes)

    def _ensure_pane(self, pid):
        if pid not in self.panes:
            pane = Pane(
                self.by_id[pid],
                self.profiles.get(pid),
                start_url=self.current_urls.get(pid),
            )
            pane.close_requested.connect(self.close_pane)
            pane.maximize_requested.connect(self.toggle_maximize)
            pane.url_changed.connect(self._on_pane_url_changed)
            pane.external_link_requested.connect(self.open_overlay)
            pane.swap_requested.connect(self.swap_panes)
            pane.login_popup_requested.connect(
                lambda request, p=pid: self.open_login_popup(p, request)
            )
            self.panes[pid] = pane
        return self.panes[pid]

    def open_overlay(self, url):
        if not url:
            return
        overlay = LinkOverlay(url, parent=self)
        self._track_dialog(overlay)
        overlay.show()

    def open_login_popup(self, pid, request):
        provider = self.by_id.get(pid)
        if provider is None:
            return
        profile = self.profiles.get(pid)
        popup = LoginPopup(provider, profile, request, parent=self)
        popup.login_popup_requested.connect(
            lambda req, p=pid: self.open_login_popup(p, req)
        )
        popup.external_link_requested.connect(self.open_overlay)
        self._track_dialog(popup)
        popup.show()

    def _track_dialog(self, dialog):
        self._dialogs.add(dialog)
        dialog.finished.connect(
            lambda _result, d=dialog: self._dialogs.discard(d)
        )

    def _on_pane_url_changed(self, pid, url):
        provider = self.by_id.get(pid)
        if provider is not None and is_allowed_url(provider, url):
            self.current_urls[pid] = url
            self._schedule_save()

    def _apply_layout(self, equalize=True, restore_sizes=False):
        ids = list(self.selection)
        if not ids:
            self.maximized_id = None
            self._hide_all_panes()
            self.root_stack.setCurrentWidget(self.empty_page)
            self._update_active([])
            return

        if self.maximized_id not in ids:
            self.maximized_id = None

        for pid in ids:
            self._ensure_pane(pid)

        visible_ids = [self.maximized_id] if self.maximized_id else ids
        n = len(ids)

        if n == 4:
            top_ids, bottom_ids = ids[:2], ids[2:]
            self._detach_unwanted(self.h_splitter, ())
            self._fill_splitter(self.top_splitter, top_ids)
            self._fill_splitter(self.bottom_splitter, bottom_ids)
            self.root_stack.setCurrentWidget(self.v_splitter)

            if self.maximized_id:
                if self.maximized_id in top_ids:
                    self.top_splitter.show()
                    self.bottom_splitter.hide()
                else:
                    self.bottom_splitter.show()
                    self.top_splitter.hide()
            else:
                self.top_splitter.show()
                self.bottom_splitter.show()

            self._set_panes_visible(ids, visible_ids)

            if not self.maximized_id:
                if equalize:
                    self.top_splitter.setSizes([1000, 1000])
                    self.bottom_splitter.setSizes([1000, 1000])
                    self.v_splitter.setSizes([500, 500])
                elif restore_sizes:
                    self._restore_sizes()
        else:
            self._detach_unwanted(self.top_splitter, ())
            self._detach_unwanted(self.bottom_splitter, ())
            self.top_splitter.hide()
            self.bottom_splitter.hide()
            self._fill_splitter(self.h_splitter, ids)
            self.root_stack.setCurrentWidget(self.h_splitter)
            self._set_panes_visible(ids, visible_ids)

            if not self.maximized_id:
                if equalize:
                    self.h_splitter.setSizes([1000] * n)
                elif restore_sizes:
                    self._restore_sizes()

        self._update_active(visible_ids)

    def _detach_unwanted(self, splitter, keep_ids):
        for i in range(splitter.count() - 1, -1, -1):
            w = splitter.widget(i)
            if isinstance(w, Pane) and w.pid not in keep_ids:
                w.setParent(self)
                w.hide()

    def _fill_splitter(self, splitter, ids):
        for i in range(splitter.count() - 1, -1, -1):
            w = splitter.widget(i)
            if isinstance(w, Pane) and w.pid not in ids:
                w.setParent(self)
                w.hide()

        for idx, pid in enumerate(ids):
            pane = self.panes[pid]
            if splitter.indexOf(pane) != idx:
                splitter.insertWidget(idx, pane)

        for idx in range(splitter.count()):
            splitter.setStretchFactor(idx, 1)

    def _set_panes_visible(self, ids, visible_ids):
        for pid in ids:
            pane = self.panes[pid]
            if pid in visible_ids:
                pane.show()
            else:
                pane.hide()

    def _hide_all_panes(self):
        for splitter in (
            self.h_splitter, self.top_splitter, self.bottom_splitter
        ):
            self._detach_unwanted(splitter, ())
        for pane in self.panes.values():
            if pane.parent() is not self:
                pane.setParent(self)
            pane.hide()

    def _update_active(self, visible_ids=None):
        if visible_ids is None:
            visible_ids = (
                [self.maximized_id] if self.maximized_id
                else list(self.selection)
            )
        if self.active_pid not in visible_ids:
            self.active_pid = visible_ids[0] if visible_ids else None

        for pid, pane in self.panes.items():
            want = (pid == self.active_pid and pid in visible_ids)
            if bool(pane.property("active")) != want:
                pane.setProperty("active", want)
                pane.style().unpolish(pane)
                pane.style().polish(pane)
                pane.update()

    @staticmethod
    def _focus_in_pane(pane, widget):
        if widget is None:
            return False
        if widget is pane or pane.isAncestorOf(widget):
            return True
        proxy = pane.view.focusProxy()
        return proxy is not None and (
            widget is proxy or proxy.isAncestorOf(widget)
        )

    def _on_focus_changed(self, old, new):
        if new is None:
            return
        for pid, pane in self.panes.items():
            if self._focus_in_pane(pane, new) and pid in self.selection:
                if self.maximized_id is None or pid == self.maximized_id:
                    if self.active_pid != pid:
                        self.active_pid = pid
                        self._update_active()
                break