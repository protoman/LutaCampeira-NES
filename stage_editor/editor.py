#!/usr/bin/env python3
"""LutaCampeira stage editor: paint a stage without breaking the NES colour rules."""
import sys

from PyQt5.QtCore import QPoint, QProcess, QRect, Qt
from PyQt5.QtCore import pyqtSignal as Signal
from PyQt5.QtGui import QColor, QImage, QKeySequence, QPainter, QPen
from PyQt5.QtWidgets import (QAction, QActionGroup, QApplication, QCheckBox, QComboBox, QDialog, QGridLayout,
                             QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QScrollArea, QToolBar,
                             QVBoxLayout, QWidget)

import model
from model import BLACK, FIRST_ROW, H, HIDDEN_FROM, HUD_SET, TILE_LIMIT, W

PINK = QColor(255, 0, 255)


def qcolor(stage, code):
    return QColor(*[int(v) for v in stage.rgb[code]])


class Canvas(QWidget):
    changed = Signal()
    hovered = Signal(int, int)
    picked = Signal(int)
    message = Signal(str)

    def __init__(self):
        super().__init__()
        self.stage, self.zoom = None, 4
        self.tool, self.colour, self.strict, self.grid = "pencil", BLACK, True, True
        self.selection, self.floating, self.clipboard = None, None, None
        self.drag_from, self.hover = None, (0, 0)
        self.squares = None                       # selected squares, counted in squares
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

    def set_stage(self, stage):
        self.stage, self.selection, self.floating, self.squares = stage, None, None, None
        self.resize_to_zoom()

    def resize_to_zoom(self):
        self.setFixedSize(W * self.zoom, H * self.zoom)
        self.update()

    def pixel(self, event):
        p = event.localPos()
        return int(p.x() // self.zoom), int(p.y() // self.zoom)

    # ---- drawing ----
    def paintEvent(self, event):
        if not self.stage:
            return
        z, s = self.zoom, self.stage
        p = QPainter(self)
        im = s.image()
        if self.floating:
            x, y, block = self.floating
            im.paste(model.Image.fromarray(s.rgb[block].astype("uint8")), (x, y))
        data = im.tobytes()
        qim = QImage(data, W, H, W * 3, QImage.Format_RGB888)
        p.drawImage(QRect(0, 0, W * z, H * z), qim)
        p.fillRect(0, 0, W * z, FIRST_ROW * 8 * z, QColor(60, 60, 60, 160))
        p.fillRect(0, HIDDEN_FROM * z, W * z, (H - HIDDEN_FROM) * z, QColor(128, 0, 0, 90))
        if self.grid and z >= 2:
            p.setPen(QPen(QColor(255, 255, 0, 90), 1))
            for x in range(0, W + 1, 8):
                p.drawLine(x * z, 0, x * z, H * z)
            for y in range(0, H + 1, 8):
                p.drawLine(0, y * z, W * z, y * z)
        p.setPen(QPen(PINK, 2))
        for tx, ty in s.bad_squares():
            p.drawRect(tx * 8 * z + 1, ty * 8 * z + 1, 8 * z - 2, 8 * z - 2)
        tx, ty = self.hover
        p.setPen(QPen(QColor(255, 255, 255), 1))
        p.drawRect(tx * 8 * z, ty * 8 * z, 8 * z, 8 * z)
        if self.squares:
            r = self.squares
            p.setPen(QPen(QColor(0, 0, 0), 5))
            p.drawRect(r.x() * 8 * z, r.y() * 8 * z, r.width() * 8 * z, r.height() * 8 * z)
            p.setPen(QPen(QColor(0, 255, 255), 3))
            p.drawRect(r.x() * 8 * z, r.y() * 8 * z, r.width() * 8 * z, r.height() * 8 * z)
        rect = self.selection
        if self.floating:
            x, y, block = self.floating
            rect = QRect(x, y, block.shape[1], block.shape[0])
        if rect:
            p.setPen(QPen(QColor(255, 255, 255), 2, Qt.DashLine))
            p.drawRect(rect.x() * z, rect.y() * z, rect.width() * z, rect.height() * z)

    # ---- mouse ----
    def mousePressEvent(self, event):
        if not self.stage:
            return
        x, y = self.pixel(event)
        if not (0 <= x < W and 0 <= y < H):
            return
        if event.button() == Qt.RightButton:
            self.picked.emit(int(self.stage.codes[y, x]))
            return
        if self.tool == "pencil":
            self.stage.remember()
            self.paint(x, y)
            self.drag_from = (x, y)
        elif self.tool == "fill":
            self.stage.remember()
            self.fill(x, y)
        elif self.tool == "square":
            self.drag_from = (x // 8, y // 8)
            self.squares = QRect(x // 8, y // 8, 1, 1)
        elif self.tool == "select":
            if self.floating and QRect(self.floating[0], self.floating[1], self.floating[2].shape[1],
                                       self.floating[2].shape[0]).contains(x, y):
                self.drag_from = (x - self.floating[0], y - self.floating[1])
            elif self.selection and self.selection.contains(x, y):
                self.lift(copy=bool(event.modifiers() & Qt.ControlModifier))
                self.drag_from = (x - self.floating[0], y - self.floating[1])
            else:
                self.drop()
                self.selection, self.drag_from = None, (x, y)
        self.update()
        self.changed.emit()

    def mouseMoveEvent(self, event):
        if not self.stage:
            return
        x, y = self.pixel(event)
        if not (0 <= x < W and 0 <= y < H):
            return
        self.hover = (x // 8, y // 8)
        self.hovered.emit(x, y)
        if event.buttons() & Qt.LeftButton and self.drag_from is not None:
            if self.tool == "pencil":
                for px, py in line(self.drag_from, (x, y)):
                    self.paint(px, py)
                self.drag_from = (x, y)
            elif self.tool == "square":
                x0, y0, tx, ty = *self.drag_from, x // 8, y // 8
                self.squares = QRect(QPoint(min(x0, tx), min(y0, ty)), QPoint(max(x0, tx), max(y0, ty)))
            elif self.tool == "select":
                if self.floating:
                    self.floating = (x - self.drag_from[0], y - self.drag_from[1], self.floating[2])
                else:
                    x0, y0 = self.drag_from
                    self.selection = QRect(QPoint(min(x0, x), min(y0, y)), QPoint(max(x0, x), max(y0, y)))
            self.changed.emit()
        self.update()

    def mouseReleaseEvent(self, event):
        self.drag_from = None

    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            self.zoom = max(2, min(16, self.zoom + (1 if event.angleDelta().y() > 0 else -1)))
            self.resize_to_zoom()
        else:
            event.ignore()

    # ---- actions ----
    def paint(self, x, y):
        if not self.stage.paint(x, y, self.colour, self.strict) and y >= FIRST_ROW * 8:
            self.message.emit("Refused: no colour set holds that square with this colour. "
                              "Pick a set for the square (keys 1-4) or turn off 'Keep to the rules'.")

    def fill(self, x, y):
        s = self.stage
        old, todo, done = s.codes[y, x], [(x, y)], set()
        while todo:
            px, py = todo.pop()
            if (px, py) in done or not (0 <= px < W and FIRST_ROW * 8 <= py < H) or s.codes[py, px] != old:
                continue
            done.add((px, py))
            self.paint(px, py)
            todo += [(px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)]

    def chosen(self):
        """The squares a set would be given to: the selected ones, or the one under the mouse."""
        r = self.squares
        if not r:
            return [self.hover]
        return [(tx, ty) for ty in range(r.y(), r.y() + r.height()) for tx in range(r.x(), r.x() + r.width())]

    def use_set(self, k):
        if self.stage:
            self.drop()
            self.stage.remember()
            for tx, ty in self.chosen():
                self.stage.use_set(tx, ty, k)
            self.update()
            self.changed.emit()

    def lift(self, copy=False):
        """Turn the selection into a piece that floats above the picture."""
        r = self.selection
        self.stage.remember()
        block = self.stage.copy(r.x(), r.y(), r.width(), r.height())
        if not copy:
            blank = block.copy()
            blank[:] = self.colour
            self.stage.stamp(r.x(), r.y(), blank)
        self.floating, self.selection = (r.x(), r.y(), block), None

    def drop(self):
        if self.floating:
            x, y, block = self.floating
            self.stage.stamp(x, y, block)
            self.selection = QRect(x, y, block.shape[1], block.shape[0])
            self.floating = None
            self.update()
            self.changed.emit()

    def copy(self):
        r = self.selection
        if r:
            self.clipboard = self.stage.copy(r.x(), r.y(), r.width(), r.height())

    def paste(self):
        if self.clipboard is not None:
            self.drop()
            self.stage.remember()
            self.floating = (self.hover[0] * 8, self.hover[1] * 8, self.clipboard.copy())
            self.selection, self.tool = None, "select"
            self.update()

    def keyPressEvent(self, event):
        moves = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0), Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1)}
        if event.key() in moves and (self.selection or self.floating):
            if not self.floating:
                self.lift()
            dx, dy = moves[event.key()]
            self.floating = (self.floating[0] + dx, self.floating[1] + dy, self.floating[2])
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.drop()
        elif event.key() == Qt.Key_Escape:
            self.drop()
            self.selection = self.squares = None
        else:
            return super().keyPressEvent(event)
        self.update()


def line(a, b):
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
    return [(round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1)]


def swatch(stage, code, size=30):
    b = QPushButton()
    b.setFixedSize(size, size)
    b.setStyleSheet(f"background:{qcolor(stage, code).name()}; border:1px solid #555;")
    b.setToolTip(f"${code:02X}  {qcolor(stage, code).name()}")
    b.setFocusPolicy(Qt.NoFocus)
    return b


class ColourChooser(QDialog):
    def __init__(self, stage, parent):
        super().__init__(parent)
        self.setWindowTitle("NES colour (as FCEUX shows it)")
        self.code = None
        grid = QGridLayout(self)
        for code in [BLACK] + model.USABLE_CODES:
            if code == BLACK:
                continue
            b = swatch(stage, code)
            b.clicked.connect(lambda _=False, c=code: self.choose(c))
            grid.addWidget(b, code // 16, code % 16)

    def choose(self, code):
        self.code = code
        self.accept()


class Editor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.stage = None
        self.canvas = Canvas()
        self.canvas.changed.connect(self.status)
        self.canvas.hovered.connect(self.hover)
        self.canvas.picked.connect(self.choose_colour)
        self.canvas.message.connect(lambda m: self.statusBar().showMessage(m, 6000))

        bar = QToolBar()
        bar.setMovable(False)
        self.addToolBar(bar)
        self.names = QComboBox()
        self.names.addItems(model.stage_names())
        self.names.setFocusPolicy(Qt.NoFocus)
        self.names.currentTextChanged.connect(self.open)
        bar.addWidget(self.names)
        tools = QActionGroup(self)
        for text, key, tool in (("Pencil", "P", "pencil"), ("Fill", "F", "fill"), ("Select / move", "S", "select"),
                                ("Square palette", "Q", "square")):
            a = QAction(text, self, checkable=True, shortcut=key)
            a.triggered.connect(lambda _=False, t=tool: self.use_tool(t))
            tools.addAction(a)
            bar.addAction(a)
        tools.actions()[0].setChecked(True)
        bar.addSeparator()
        for text, key, run in (("Undo", QKeySequence.Undo, self.undo), ("Redo", QKeySequence.Redo, self.redo),
                               ("Copy", QKeySequence.Copy, self.canvas.copy), ("Paste", QKeySequence.Paste, self.canvas.paste),
                               ("Save", QKeySequence.Save, self.save), ("Save and build", "Ctrl+B", self.build)):
            a = QAction(text, self, shortcut=key)
            a.triggered.connect(lambda _=False, f=run: f())
            bar.addAction(a)
        for k in range(4):
            a = QAction(f"Set {k + 1}", self, shortcut=str(k + 1))
            a.triggered.connect(lambda _=False, k=k: self.canvas.use_set(k))
            self.addAction(a)

        side = QWidget()
        side.setFixedWidth(330)
        layout = QVBoxLayout(side)
        layout.addWidget(QLabel("<b>Colour sets</b><br>Click a colour to paint with it.<br>Click ✎ to change it."))
        self.sets = QVBoxLayout()
        layout.addLayout(self.sets)
        self.split = QCheckBox("Set 3: own colours below the bars")
        self.split.setFocusPolicy(Qt.NoFocus)
        self.split.clicked.connect(self.toggle_split)
        layout.addWidget(self.split)
        for text, value, attr in (("Keep to the rules", True, "strict"), ("Show the 8x8 grid", True, "grid")):
            box = QCheckBox(text)
            box.setChecked(value)
            box.setFocusPolicy(Qt.NoFocus)
            box.toggled.connect(lambda on, a=attr: (setattr(self.canvas, a, on), self.canvas.update()))
            layout.addWidget(box)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        layout.addStretch()
        help_text = QLabel("<b>Square palette</b> (Q): click or drag to choose squares, then click a set or press 1-4. ● is the set in use, ✓ fits without changing colours. Esc lets go.<br>Right click: pick a colour.<br>"
                           "Ctrl+wheel: zoom.<br>Selection: drag to move, Ctrl+drag to copy, arrows to nudge, "
                           "Enter to drop. Moving leaves the current colour behind.<br>"
                           "Pink outline: no set holds that square.<br>Grey top: health bars.<br>"
                           "Red bottom: never on screen.")
        help_text.setWordWrap(True)
        layout.addWidget(help_text)

        scroll = QScrollArea()
        scroll.setWidget(self.canvas)
        central = QWidget()
        row = QHBoxLayout(central)
        row.addWidget(scroll, 1)
        row.addWidget(side)
        self.setCentralWidget(central)
        self.process = None
        self.resize(1500, 1000)
        if self.names.count():
            self.open(self.names.currentText())
        else:
            self.info.setText("Run 'make' once in the game folder first.")

    # ---- stage ----
    def may_discard(self):
        return not (self.stage and self.stage.dirty) or QMessageBox.question(
            self, "Unsaved changes", f"Discard the unsaved changes to {self.stage.name}?") == QMessageBox.Yes

    def open(self, name):
        if self.stage and name == self.stage.name:
            return
        if not self.may_discard():
            self.names.setCurrentText(self.stage.name)
            return
        self.stage = model.Stage(name)
        self.canvas.set_stage(self.stage)
        self.canvas.colour = BLACK
        self.setWindowTitle(f"Stage editor: {name}")
        self.refresh()
        if self.stage.unimported_export():
            QMessageBox.information(self, "Painted elsewhere",
                                    f"art/redraw/export/{name}.png has changes that are not in the game. "
                                    "They are not shown here.")

    def refresh(self):
        while self.sets.count():
            item = self.sets.takeAt(0)
            item.widget().hide()
            item.widget().deleteLater()
        s = self.stage
        self.set_buttons = []
        for k in range(4):
            box = QWidget()
            row = QHBoxLayout(box)
            row.setContentsMargins(0, 0, 0, 0)
            give = QPushButton(f"Set {k + 1}")
            give.setFixedSize(70, 34)
            give.setFocusPolicy(Qt.NoFocus)
            give.setToolTip("Give this set to the selected squares")
            give.clicked.connect(lambda _=False, k=k: self.give_set(k))
            row.addWidget(give)
            self.set_buttons.append(give)
            locked = k == HUD_SET and not s.split
            for i, code in enumerate(s.colours_of(k)):
                b = swatch(s, code, 34)
                if code == self.canvas.colour:
                    b.setStyleSheet(b.styleSheet().replace("1px solid #555", "3px solid #f0f"))
                b.clicked.connect(lambda _=False, c=code: self.choose_colour(c))
                row.addWidget(b)
                if i and not locked:
                    edit = QPushButton("✎")
                    edit.setFixedSize(16, 34)
                    edit.setFocusPolicy(Qt.NoFocus)
                    edit.clicked.connect(lambda _=False, k=k, i=i: self.edit_set(k, i - 1))
                    row.addWidget(edit)
            row.addStretch()
            self.sets.addWidget(box)
        self.split.setChecked(s.split)
        self.canvas.update()
        self.status()

    def give_set(self, k):
        if self.canvas.squares:
            self.canvas.use_set(k)
        else:
            self.statusBar().showMessage("First choose squares with 'Square palette' (Q).", 6000)

    def mark_sets(self):
        """Show on the set buttons which set the selected squares use and which fit them as they are."""
        s, squares = self.stage, self.canvas.squares and self.canvas.chosen()
        for k, button in enumerate(self.set_buttons):
            uses = bool(squares) and all(s.cells[ty, tx] == k for tx, ty in squares)
            fits = bool(squares) and all(k in s.fitting_sets(tx, ty) for tx, ty in squares)
            button.setText(f"Set {k + 1}" + (" ●" if uses else " ✓" if fits else ""))

    def status(self):
        self.mark_sets()
        s = self.stage
        bad, tiles = len(s.bad_squares()), s.tile_count()
        over = f"  <b>({tiles - TILE_LIMIT} over: lookalikes will be merged)</b>" if tiles > TILE_LIMIT else ""
        self.info.setText(f"Squares breaking the rules: <b>{bad}</b><br>Different squares: {tiles} of "
                          f"{TILE_LIMIT}{over}<br>{'Unsaved changes' if s.dirty else 'Saved'}")

    def hover(self, x, y):
        s, tx, ty = self.stage, x // 8, y // 8
        if ty < FIRST_ROW:
            return self.statusBar().showMessage("Health bars: not editable")
        fits = s.fitting_sets(tx, ty)
        uses = s.cells[ty, tx]
        text = f"x {x}  y {y}   square {tx},{ty}   "
        text += f"set {uses + 1}; fits sets {', '.join(str(k + 1) for k in fits)}" if fits else "no set fits this square"
        self.statusBar().showMessage(text)

    # ---- actions ----
    def use_tool(self, tool):
        self.canvas.drop()
        self.canvas.tool, self.canvas.selection, self.canvas.squares = tool, None, None
        self.canvas.update()

    def choose_colour(self, code):
        self.canvas.colour = code
        self.refresh()

    def edit_set(self, k, position):
        chooser = ColourChooser(self.stage, self)
        if chooser.exec_() and chooser.code is not None:
            self.canvas.drop()
            self.stage.remember()
            self.stage.change_set_colour(k, position, chooser.code)
            self.canvas.colour = chooser.code
            self.refresh()

    def toggle_split(self, on):
        self.canvas.drop()
        self.stage.remember()
        self.stage.set_split(on)
        self.refresh()

    def undo(self):
        self.canvas.floating = self.canvas.selection = None
        self.stage.undo()
        self.refresh()

    def redo(self):
        self.canvas.floating = self.canvas.selection = None
        self.stage.redo()
        self.refresh()

    def save(self):
        self.canvas.drop()
        path = self.stage.save()
        self.status()
        self.statusBar().showMessage(f"Saved {path}", 6000)

    def build(self):
        if self.process and self.process.state() != QProcess.NotRunning:
            return
        self.save()
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(model.ROOT))
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.finished.connect(self.built)
        self.process.start("make")
        self.statusBar().showMessage("Building...")

    def built(self, code, _status):
        out = bytes(self.process.readAllStandardOutput()).decode(errors="replace")
        mine = [l for l in out.splitlines() if l.startswith(self.stage.name)]
        if code:
            QMessageBox.warning(self, "Build failed", out[-2000:])
        else:
            QMessageBox.information(self, "Built", "\n".join(mine) or "The game was built.")

    def closeEvent(self, event):
        event.accept() if self.may_discard() else event.ignore()


def main():
    app = QApplication(sys.argv)
    window = Editor()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
