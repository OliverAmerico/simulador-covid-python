import sys
import random
import numpy as np
import pyqtgraph as pg

from PyQt6.QtCore import Qt, QTimer, QSize
from PyQt6.QtGui import QColor, QPainter, QPen, QFont
from PyQt6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QSlider, QSizePolicy,
    QSpacerItem, QProgressBar
)

# =========================================================
# ESTADOS
# =========================================================
SANO = 0
INFECTADO = 1
RECUPERADO = 2
MUERTO = 3

COLORS = {
    SANO: QColor("#21d65f"),
    INFECTADO: QColor("#ff3b3b"),
    RECUPERADO: QColor("#36a2ff"),
    MUERTO: QColor("#9c47ff"),
}

# =========================================================
# SIMULACIÓN
# =========================================================
class CovidSimulation:
    def __init__(self, size=100):
        self.size = size
        self.grid = np.zeros((size, size), dtype=np.uint8)
        self.days_infected = np.zeros((size, size), dtype=np.uint16)
        self.day = 0
        self.max_days = 200

        self.history_s = []
        self.history_i = []
        self.history_r = []
        self.history_m = []

    def reset(self, size=100, initial_infected=250, max_days=200):
        self.size = size
        self.grid = np.zeros((size, size), dtype=np.uint8)
        self.days_infected = np.zeros((size, size), dtype=np.uint16)
        self.day = 0
        self.max_days = max_days

        self.history_s = []
        self.history_i = []
        self.history_r = []
        self.history_m = []

        total = size * size
        initial_infected = min(initial_infected, total)

        coords = random.sample([(i, j) for i in range(size) for j in range(size)], initial_infected)
        for i, j in coords:
            self.grid[i, j] = INFECTADO
            self.days_infected[i, j] = 1

        self._save_stats()

    def reinfect(self, amount=50):
        sanos = np.argwhere(self.grid == SANO)
        if len(sanos) == 0:
            return
        amount = min(amount, len(sanos))
        chosen = sanos[np.random.choice(len(sanos), amount, replace=False)]
        for i, j in chosen:
            self.grid[i, j] = INFECTADO
            self.days_infected[i, j] = 1

    def moore_neighbors(self, x, y):
        n = self.size
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if 0 <= nx < n and 0 <= ny < n:
                    yield nx, ny

    def step(self, p_contagio=0.38, dias_recuperacion=14, p_muerte=0.02):
        if self.day >= self.max_days:
            return False

        new_grid = self.grid.copy()
        new_days = self.days_infected.copy()

        for i in range(self.size):
            for j in range(self.size):
                estado = self.grid[i, j]

                if estado == SANO:
                    infectados_vecinos = 0
                    for ni, nj in self.moore_neighbors(i, j):
                        if self.grid[ni, nj] == INFECTADO:
                            infectados_vecinos += 1

                    if infectados_vecinos > 0:
                        prob = 1 - ((1 - p_contagio) ** infectados_vecinos)
                        if random.random() < prob:
                            new_grid[i, j] = INFECTADO
                            new_days[i, j] = 1

                elif estado == INFECTADO:
                    new_days[i, j] += 1

                    if random.random() < p_muerte:
                        new_grid[i, j] = MUERTO
                        new_days[i, j] = 0
                    elif new_days[i, j] >= dias_recuperacion:
                        new_grid[i, j] = RECUPERADO
                        new_days[i, j] = 0

        self.grid = new_grid
        self.days_infected = new_days
        self.day += 1
        self._save_stats()
        return True

    def _save_stats(self):
        self.history_s.append(int(np.sum(self.grid == SANO)))
        self.history_i.append(int(np.sum(self.grid == INFECTADO)))
        self.history_r.append(int(np.sum(self.grid == RECUPERADO)))
        self.history_m.append(int(np.sum(self.grid == MUERTO)))

    def stats(self):
        s = int(np.sum(self.grid == SANO))
        i = int(np.sum(self.grid == INFECTADO))
        r = int(np.sum(self.grid == RECUPERADO))
        m = int(np.sum(self.grid == MUERTO))
        total = self.size * self.size
        return s, i, r, m, total


# =========================================================
# WIDGET DEL MAPA
# =========================================================
class GridMapWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.grid = None
        self.zoom = 1.0
        self.setMinimumSize(360, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_data(self, grid):
        self.grid = grid
        self.update()

    def set_zoom(self, zoom_value):
        self.zoom = zoom_value
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        # Fondo panel
        painter.fillRect(self.rect(), QColor("#05111d"))
        painter.setPen(QPen(QColor("#0f6b9b"), 2))
        painter.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 12, 12)

        if self.grid is None:
            return

        n = self.grid.shape[0]
        margin = 12
        draw_rect = self.rect().adjusted(margin, margin + 22, -margin, -margin - 20)

        w = draw_rect.width()
        h = draw_rect.height()

        base_cell = min(w / n, h / n)
        cell = max(2, int(base_cell * self.zoom))

        total_w = cell * n
        total_h = cell * n

        start_x = draw_rect.x() + max(0, (w - total_w) // 2)
        start_y = draw_rect.y() + max(0, (h - total_h) // 2)

        # Fondo interno
        painter.fillRect(draw_rect, QColor("#06131f"))

        gap = 1
        for i in range(n):
            for j in range(n):
                state = int(self.grid[i, j])
                color = COLORS.get(state, QColor("#1f2a35"))
                x = start_x + j * cell
                y = start_y + i * cell
                painter.fillRect(x, y, cell - gap, cell - gap, color)

        # Título mapa
        painter.setPen(QColor("#e8f4ff"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(16, 20, "MAPA DE SIMULACIÓN")


# =========================================================
# COMPONENTES UI
# =========================================================
def make_neon_frame():
    frame = QFrame()
    frame.setObjectName("panel")
    return frame

def make_small_label(text, color="#8cb8d6"):
    lbl = QLabel(text)
    lbl.setStyleSheet(f"color:{color}; font-size:12px;")
    return lbl

class NavButton(QPushButton):
    def __init__(self, text, active=False):
        super().__init__(text)
        self.setFixedHeight(42)
        if active:
            self.setObjectName("navActive")
        else:
            self.setObjectName("navButton")

class StatCard(QFrame):
    def __init__(self, title, color, value="0", percent="0.0%"):
        super().__init__()
        self.setObjectName("statCard")
        self.setStyleSheet(f"""
            QFrame#statCard {{
                background-color: rgba(8,20,35,0.95);
                border: 1px solid {color};
                border-radius: 12px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(4)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet(f"color:{color}; font-size:13px; font-weight:700;")
        self.value_lbl = QLabel(value)
        self.value_lbl.setStyleSheet("color:#eaf6ff; font-size:20px; font-weight:800;")
        self.perc_lbl = QLabel(percent)
        self.perc_lbl.setStyleSheet(f"color:{color}; font-size:13px; font-weight:600;")

        lay.addWidget(self.title_lbl)
        lay.addWidget(self.value_lbl)
        lay.addWidget(self.perc_lbl)

    def update_values(self, value, percent):
        self.value_lbl.setText(str(value))
        self.perc_lbl.setText(percent)

class RuleCard(QFrame):
    def __init__(self, title, color, desc):
        super().__init__()
        self.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(7,18,31,0.98);
                border: 1px solid {color};
                border-radius: 12px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(5)

        t = QLabel(title)
        t.setStyleSheet(f"color:{color}; font-size:12px; font-weight:800;")
        d = QLabel(desc)
        d.setWordWrap(True)
        d.setStyleSheet("color:#d8ebff; font-size:10px;")
        lay.addWidget(t)
        lay.addWidget(d)

class SliderRow(QFrame):
    def __init__(self, number, title, min_text, max_text, minimum, maximum, value, factor=1, value_format=None):
        super().__init__()
        self.factor = factor
        self.value_format = value_format
        self.setStyleSheet("background: transparent;")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(1)

        top = QHBoxLayout()
        self.lbl_title = QLabel(f"{number}  {title}")
        self.lbl_title.setStyleSheet("color:#d9eeff; font-size:12px; font-weight:600;")

        self.value_lbl = QLabel("")
        self.value_lbl.setFixedWidth(68)
        self.value_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_lbl.setStyleSheet("""
            background-color: rgba(8,18,30,0.95);
            color: white;
            border: 1px solid #1a7fb0;
            border-radius: 8px;
            padding: 4px;
            font-size: 12px;
            font-weight: 700;
        """)
        top.addWidget(self.lbl_title)
        top.addStretch()
        top.addWidget(self.value_lbl)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(minimum)
        self.slider.setMaximum(maximum)
        self.slider.setValue(value)
        self.slider.valueChanged.connect(self.update_value_label)

        bottom = QHBoxLayout()
        lbl_min = QLabel(min_text)
        lbl_max = QLabel(max_text)
        lbl_min.setStyleSheet("color:#79a6c7; font-size:10px;")
        lbl_max.setStyleSheet("color:#79a6c7; font-size:10px;")
        bottom.addWidget(lbl_min)
        bottom.addStretch()
        bottom.addWidget(lbl_max)

        lay.addLayout(top)
        lay.addWidget(self.slider)
        lay.addLayout(bottom)
        self.update_value_label()

    def real_value(self):
        return self.slider.value() / self.factor

    def update_value_label(self):
        v = self.real_value()
        if self.value_format:
            self.value_lbl.setText(self.value_format(v))
        else:
            if float(v).is_integer():
                self.value_lbl.setText(str(int(v)))
            else:
                self.value_lbl.setText(f"{v:.2f}")


# =========================================================
# VENTANA PRINCIPAL
# =========================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("COVID SIMULADOR CELULAR")
        self.resize(1366, 720)
        self.setMinimumSize(1100, 640)

        self.sim = CovidSimulation(100)
        self.sim.reset(size=100, initial_infected=250, max_days=200)

        self.timer = QTimer()
        self.timer.timeout.connect(self.run_step)
        self.timer.start(200)
        self.running = False

        self.build_ui()
        self.apply_styles()
        self.refresh_all()

    # -----------------------------------------------------
    # UI
    # -----------------------------------------------------
    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        root.addWidget(self.build_header())

        content = QGridLayout()
        content.setHorizontalSpacing(10)
        content.setVerticalSpacing(10)
        root.addLayout(content, 1)

        self.left_panel = self.build_left_panel()
        self.map_panel = self.build_map_panel()
        self.chart_panel = self.build_chart_panel()
        self.stats_row = self.build_stats_row()  # se actualiza, pero no ocupa espacio extra
        self.rules_panel = self.build_rules_panel()
        self.summary_panel = self.build_summary_panel()

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)
        right_layout.addWidget(self.chart_panel, 5)
        right_layout.addWidget(self.rules_panel, 4)

        content.addWidget(self.left_panel, 0, 0, 1, 1)
        content.addWidget(self.map_panel, 0, 1, 1, 1)
        content.addWidget(right_panel, 0, 2, 1, 1)
        content.addWidget(self.summary_panel, 1, 0, 1, 3)

        content.setColumnStretch(0, 0)
        content.setColumnStretch(1, 5)
        content.setColumnStretch(2, 5)
        content.setRowStretch(0, 1)
        content.setRowStretch(1, 0)


    def build_header(self):
        header = make_neon_frame()
        header.setFixedHeight(58)
        lay = QHBoxLayout(header)
        lay.setContentsMargins(14, 6, 14, 6)

        left = QVBoxLayout()
        title = QLabel("COVID SIMULADOR CELULAR")
        title.setStyleSheet("color:#eaf7ff; font-size:19px; font-weight:800;")
        subtitle = QLabel("Simulador de Autómatas Celulares")
        subtitle.setStyleSheet("color:#8ab9d8; font-size:12px;")
        left.addWidget(title)
        left.addWidget(subtitle)

        author = QLabel("Proyecto realizado por: Oliver Calcinas")
        author.setStyleSheet("color:#49cfff; font-size:13px; font-weight:800;")

        status = QLabel("  ●  SIMULACIÓN ACTIVA  ")
        status.setStyleSheet("""
            background-color: rgba(7,30,18,0.95);
            color:#dfffe8;
            border:1px solid #14d86b;
            border-radius: 14px;
            padding: 8px 14px;
            font-weight:700;
        """)

        lay.addLayout(left)
        lay.addStretch()
        lay.addWidget(author)
        lay.addStretch()
        lay.addWidget(status)

        return header

    def build_left_panel(self):
        panel = make_neon_frame()
        panel.setFixedWidth(270)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(7)

        title = QLabel("CONTROLES DE SIMULACIÓN")
        title.setStyleSheet("color:#47d8ff; font-size:14px; font-weight:800;")
        lay.addWidget(title)

        btn_row1 = QHBoxLayout()
        self.btn_start = QPushButton("▶ INICIAR")
        self.btn_pause = QPushButton("⏸ PAUSAR")
        self.btn_start.clicked.connect(self.start_sim)
        self.btn_pause.clicked.connect(self.pause_sim)
        self.btn_start.setObjectName("greenButton")
        self.btn_pause.setObjectName("blueButton")
        btn_row1.addWidget(self.btn_start)
        btn_row1.addWidget(self.btn_pause)

        btn_row2 = QHBoxLayout()
        self.btn_reset = QPushButton("⟲ REINICIAR")
        self.btn_reinfect = QPushButton("⟳ REINFECTAR")
        self.btn_reset.clicked.connect(self.reset_sim)
        self.btn_reinfect.clicked.connect(self.reinfect_sim)
        self.btn_reset.setObjectName("purpleButton")
        self.btn_reinfect.setObjectName("purpleButton")
        btn_row2.addWidget(self.btn_reset)
        btn_row2.addWidget(self.btn_reinfect)

        lay.addLayout(btn_row1)
        lay.addLayout(btn_row2)

        sec1 = QLabel("PARÁMETROS CONFIGURABLES")
        sec1.setStyleSheet("color:#cfeeff; font-size:13px; font-weight:700; margin-top:4px;")
        lay.addWidget(sec1)

        self.row_size = SliderRow(
            1, "Tamaño de la población (cuadrícula)",
            "10x10", "200x200", 10, 200, 100,
            value_format=lambda v: f"{int(v)} x {int(v)}"
        )
        self.row_initial = SliderRow(
            2, "Número inicial de infectados",
            "1", "5000", 1, 5000, 250
        )
        self.row_contagio = SliderRow(
            3, "Probabilidad de contagio",
            "0.00", "1.00", 0, 100, 38,
            factor=100, value_format=lambda v: f"{v:.2f}"
        )
        self.row_recuperacion = SliderRow(
            4, "Tiempo de recuperación (días)",
            "1", "60", 1, 60, 14
        )
        self.row_muerte = SliderRow(
            5, "Probabilidad de fallecimiento",
            "0.000", "0.200", 0, 200, 20,
            factor=1000, value_format=lambda v: f"{v:.3f}"
        )
        self.row_iter = SliderRow(
            6, "Número de iteraciones (días)",
            "10", "1000", 10, 1000, 200
        )

        lay.addWidget(self.row_size)
        lay.addWidget(self.row_initial)
        lay.addWidget(self.row_contagio)
        lay.addWidget(self.row_recuperacion)
        lay.addWidget(self.row_muerte)
        lay.addWidget(self.row_iter)

        speed_lbl = QLabel("VELOCIDAD DE SIMULACIÓN")
        speed_lbl.setStyleSheet("color:#cfeeff; font-size:13px; font-weight:700;")
        lay.addWidget(speed_lbl)

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(4)
        self.speed_slider.setValue(3)
        self.speed_slider.valueChanged.connect(self.update_speed)

        speed_row = QHBoxLayout()
        for t in ["0.25x", "0.5x", "1x", "2x", "4x"]:
            lbl = QLabel(t)
            lbl.setStyleSheet("color:#79a6c7; font-size:11px;")
            speed_row.addWidget(lbl)
            speed_row.addStretch()

        self.speed_value_lbl = QLabel("1.0x")
        self.speed_value_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.speed_value_lbl.setStyleSheet("""
            background:#071726; color:white; border:1px solid #1a7fb0;
            border-radius:8px; padding:6px; font-weight:800;
        """)

        lay.addWidget(self.speed_slider)
        lay.addWidget(self.speed_value_lbl)
        lay.addLayout(speed_row)


        lay.addStretch()
        return panel

    def build_map_panel(self):
        panel = make_neon_frame()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(6)

        top = QHBoxLayout()
        left_t = QLabel("MAPA DE SIMULACIÓN")
        left_t.setStyleSheet("color:#e7f7ff; font-size:16px; font-weight:800;")
        self.day_lbl = QLabel("Día / Iteración: 0 / 200")
        self.day_lbl.setStyleSheet("color:#49cfff; font-size:14px; font-weight:700;")
        top.addWidget(left_t)
        top.addStretch()
        top.addWidget(self.day_lbl)

        self.map_widget = GridMapWidget()

        legend = QHBoxLayout()
        legend.setSpacing(10)
        for color, name in [
            ("#21d65f", "Sano"),
            ("#ff3b3b", "Infectado"),
            ("#36a2ff", "Recuperado"),
            ("#9c47ff", "Muerto"),
            ("#6a7b8d", "Vacío / Bloqueado")
        ]:
            box = QLabel("■")
            box.setStyleSheet(f"color:{color}; font-size:18px;")
            txt = QLabel(name)
            txt.setStyleSheet("color:#d9efff; font-size:12px;")
            item = QHBoxLayout()
            item.addWidget(box)
            item.addWidget(txt)
            wrap = QWidget()
            wrap.setLayout(item)
            legend.addWidget(wrap)
        legend.addStretch()

        zoom_row = QHBoxLayout()
        zoom_icon_left = QLabel("🔎")
        zoom_icon_left.setStyleSheet("font-size:16px;")
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(80)
        self.zoom_slider.setMaximum(140)
        self.zoom_slider.setValue(100)
        self.zoom_slider.valueChanged.connect(self.update_zoom)
        self.zoom_lbl = QLabel("120%")
        self.zoom_lbl.setStyleSheet("color:#d9efff; font-size:12px; font-weight:700;")
        zoom_icon_right = QLabel("☀")
        zoom_icon_right.setStyleSheet("font-size:16px;")
        zoom_row.addWidget(zoom_icon_left)
        zoom_row.addWidget(self.zoom_slider, 1)
        zoom_row.addWidget(self.zoom_lbl)
        zoom_row.addWidget(zoom_icon_right)

        lay.addLayout(top)
        lay.addWidget(self.map_widget, 1)
        lay.addLayout(legend)
        lay.addLayout(zoom_row)

        return panel

    def build_chart_panel(self):
        panel = make_neon_frame()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(12, 10, 12, 12)
        lay.setSpacing(10)

        top = QHBoxLayout()
        title = QLabel("GRÁFICOS EN TIEMPO REAL")
        title.setStyleSheet("color:#eaf7ff; font-size:16px; font-weight:800;")
        scale = QLabel("Escala:  Lineal")
        scale.setStyleSheet("""
            background:#102338; color:#d9efff; border:1px solid #2e5978;
            border-radius:10px; padding:8px 12px; font-weight:600;
        """)
        top.addWidget(title)
        top.addStretch()
        top.addWidget(scale)

        legend = QHBoxLayout()
        legend.setSpacing(18)
        for color, name in [
            ("#21d65f", "Sanos"),
            ("#ff3b3b", "Infectados"),
            ("#36a2ff", "Recuperados"),
            ("#c15cff", "Muertos")
        ]:
            bullet = QLabel("■")
            bullet.setStyleSheet(f"color:{color}; font-size:16px;")
            txt = QLabel(name)
            txt.setStyleSheet("color:#d8ecff; font-size:12px;")
            wrap = QHBoxLayout()
            wrap.addWidget(bullet)
            wrap.addWidget(txt)
            item = QWidget()
            item.setLayout(wrap)
            legend.addWidget(item)
        legend.addStretch()

        self.plot = pg.PlotWidget()
        self.plot.setBackground((4, 15, 25))
        self.plot.showGrid(x=True, y=True, alpha=0.15)
        self.plot.getAxis("left").setTextPen(pg.mkPen("#8db8d7"))
        self.plot.getAxis("bottom").setTextPen(pg.mkPen("#8db8d7"))
        self.plot.getAxis("left").setPen(pg.mkPen("#2e5a78"))
        self.plot.getAxis("bottom").setPen(pg.mkPen("#2e5a78"))
        self.plot.setLabel("bottom", "Días / Iteraciones", color="#8db8d7")
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setMinimumHeight(235)

        self.curve_s = self.plot.plot(pen=pg.mkPen("#21d65f", width=3))
        self.curve_i = self.plot.plot(pen=pg.mkPen("#ff3b3b", width=3))
        self.curve_r = self.plot.plot(pen=pg.mkPen("#36a2ff", width=3))
        self.curve_m = self.plot.plot(pen=pg.mkPen("#c15cff", width=3))

        lay.addLayout(top)
        lay.addLayout(legend)
        lay.addWidget(self.plot, 1)
        return panel

    def build_stats_row(self):
        panel = QWidget()
        lay = QHBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        self.card_s = StatCard("SANOS", "#21d65f")
        self.card_i = StatCard("INFECTADOS", "#ff3b3b")
        self.card_r = StatCard("RECUPERADOS", "#36a2ff")
        self.card_m = StatCard("MUERTOS", "#c15cff")
        self.card_v = StatCard("VACÍO / BLOQUEADO", "#8899aa")

        lay.addWidget(self.card_s)
        lay.addWidget(self.card_i)
        lay.addWidget(self.card_r)
        lay.addWidget(self.card_m)
        lay.addWidget(self.card_v)

        return panel

    def build_rules_panel(self):
        panel = make_neon_frame()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(12, 10, 12, 12)
        lay.setSpacing(10)

        title = QLabel("REGLAS DE TRANSICIÓN")
        title.setStyleSheet("color:#eaf7ff; font-size:16px; font-weight:800;")
        lay.addWidget(title)

        cards = QHBoxLayout()
        cards.setSpacing(8)
        cards.addWidget(RuleCard(
            "CONTAGIO",
            "#21d65f",
            "Un sano se contagia si al menos uno de sus vecinos está infectado y se cumple la probabilidad de contagio."
        ))
        cards.addWidget(RuleCard(
            "INFECCIÓN",
            "#ff3b3b",
            "El infectado permanece contagioso durante el tiempo de recuperación definido."
        ))
        cards.addWidget(RuleCard(
            "RECUPERACIÓN",
            "#36a2ff",
            "Tras el tiempo de recuperación, el individuo pasa a estado recuperado."
        ))
        cards.addWidget(RuleCard(
            "INMUNIDAD",
            "#53c7ff",
            "Los recuperados adquieren inmunidad y no pueden volver a infectarse."
        ))
        cards.addWidget(RuleCard(
            "MORTALIDAD",
            "#c15cff",
            "Un infectado puede fallecer con la probabilidad definida en cada iteración."
        ))

        legend = QHBoxLayout()
        legend.setSpacing(16)
        for color, txt in [
            ("#21d65f", "Sano"),
            ("#ff3b3b", "Infectado"),
            ("#36a2ff", "Recuperado"),
            ("#9c47ff", "Muerto"),
            ("#6a7b8d", "Vacío / Bloqueado")
        ]:
            lbl = QLabel(f"■ {txt}")
            lbl.setStyleSheet(f"color:{color}; font-size:12px; font-weight:700;")
            legend.addWidget(lbl)
        legend.addStretch()

        lay.addLayout(cards)
        lay.addLayout(legend)
        return panel

    def build_summary_panel(self):
        panel = make_neon_frame()
        lay = QHBoxLayout(panel)
        panel.setFixedHeight(68)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(12)

        self.sum_population = self.metric_box("Población total", "0")
        self.sum_density = self.metric_box("Densidad ocupada", "100.0%")
        self.sum_peak = self.metric_box("Pico de infectados", "0")
        self.sum_attack = self.metric_box("Tasa de ataque", "0.0%")
        self.sum_lethality = self.metric_box("Tasa de letalidad", "0.0%")
        self.sum_duration = self.metric_box("Duración simulación", "0 días")

        lay.addWidget(self.sum_population)
        lay.addWidget(self.sum_density)
        lay.addWidget(self.sum_peak)
        lay.addWidget(self.sum_attack)
        lay.addWidget(self.sum_lethality)
        lay.addWidget(self.sum_duration)

        return panel

    def metric_box(self, title, value):
        box = QFrame()
        box.setStyleSheet("""
            background-color: transparent;
            border: none;
        """)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)

        t = QLabel(title)
        t.setStyleSheet("color:#88b5d2; font-size:11px;")
        v = QLabel(value)
        v.setStyleSheet("color:#ebf8ff; font-size:18px; font-weight:800;")
        box.title_lbl = t
        box.value_lbl = v

        lay.addWidget(t)
        lay.addWidget(v)
        return box

    def build_info_panel(self):
        panel = QWidget()
        lay = QHBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        info = make_neon_frame()
        info_l = QVBoxLayout(info)
        info_l.setContentsMargins(14, 12, 14, 12)
        info_l.setSpacing(6)
        t1 = QLabel("INFORMACIÓN")
        t1.setStyleSheet("color:#eaf7ff; font-size:16px; font-weight:800;")
        d1 = QLabel(
            "Este simulador utiliza un autómata celular 2D con vecindad de Moore (8 vecinos).\n"
            "Los parámetros pueden ajustarse para explorar distintos escenarios de propagación\n"
            "y evaluar el impacto de las intervenciones."
        )
        d1.setWordWrap(True)
        d1.setStyleSheet("color:#cbe7ff; font-size:12px;")
        info_l.addWidget(t1)
        info_l.addWidget(d1)

        neighborhood = make_neon_frame()
        neighborhood.setFixedWidth(180)
        n_l = QVBoxLayout(neighborhood)
        n_l.setContentsMargins(14, 12, 14, 12)
        n_l.setSpacing(6)
        t2 = QLabel("VECINDAD")
        t2.setStyleSheet("color:#eaf7ff; font-size:16px; font-weight:800;")
        t3 = QLabel("Moore (8 vecinos)")
        t3.setStyleSheet("color:#8db8d7; font-size:12px;")
        n_l.addWidget(t2)
        n_l.addWidget(t3)

        grid_demo = QGridLayout()
        grid_demo.setSpacing(4)
        for i in range(3):
            for j in range(3):
                cell = QLabel("")
                cell.setFixedSize(16, 16)
                if i == 1 and j == 1:
                    cell.setStyleSheet("background:#36a2ff; border-radius:8px;")
                else:
                    cell.setStyleSheet("background:#7fb4d8; border-radius:8px;")
                grid_demo.addWidget(cell, i, j)
        demo_wrap = QWidget()
        demo_wrap.setLayout(grid_demo)
        n_l.addWidget(demo_wrap, alignment=Qt.AlignmentFlag.AlignCenter)
        n_l.addStretch()

        lay.addWidget(info, 1)
        lay.addWidget(neighborhood)
        return panel

    # -----------------------------------------------------
    # STYLES
    # -----------------------------------------------------
    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #020c15;
                font-family: "Segoe UI";
            }

            QFrame#panel {
                background-color: rgba(5, 18, 31, 0.96);
                border: 1px solid #0e4f73;
                border-radius: 16px;
            }

            QPushButton {
                color: white;
                border-radius: 10px;
                padding: 8px 10px;
                font-size: 13px;
                font-weight: 700;
                border: 1px solid #1c597d;
                background-color: #0e2336;
            }

            QPushButton:hover {
                border: 1px solid #2d90cc;
            }

            QPushButton#greenButton {
                background-color: #17b85d;
                border: 1px solid #34ea88;
            }

            QPushButton#blueButton {
                background-color: #16385f;
                border: 1px solid #3699ff;
            }

            QPushButton#purpleButton {
                background-color: #2f1b55;
                border: 1px solid #a352ff;
            }

            QPushButton#exportButton {
                background-color: #0e5b8e;
                border: 1px solid #34b6ff;
            }

            QPushButton#miniBlue {
                background-color: #104a75;
                border: 1px solid #36a2ff;
            }

            QPushButton#miniDark {
                background-color: #0b1d2e;
                border: 1px solid #2d5874;
            }

            QPushButton#navButton {
                background-color: #081827;
                border: 1px solid #224860;
                border-radius: 16px;
                padding: 10px 18px;
                color: #d5ecff;
                font-size: 14px;
                font-weight: 700;
            }

            QPushButton#navActive {
                background-color: #062a44;
                border: 1px solid #25a8ff;
                border-radius: 16px;
                padding: 10px 18px;
                color: #55d2ff;
                font-size: 14px;
                font-weight: 800;
            }

            QLabel {
                color: white;
            }

            QSlider::groove:horizontal {
                border: 0px;
                height: 5px;
                background: #2a3949;
                border-radius: 3px;
            }

            QSlider::sub-page:horizontal {
                background: #19b7ff;
                border-radius: 3px;
            }

            QSlider::handle:horizontal {
                background: #3fcaff;
                border: 2px solid #b8f0ff;
                width: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
        """)

    # -----------------------------------------------------
    # CONTROLES
    # -----------------------------------------------------
    def start_sim(self):
        self.running = True

    def pause_sim(self):
        self.running = False

    def reset_sim(self):
        size = int(self.row_size.real_value())
        initial = int(self.row_initial.real_value())
        max_days = int(self.row_iter.real_value())
        self.sim.reset(size=size, initial_infected=initial, max_days=max_days)
        self.refresh_all()

    def reinfect_sim(self):
        self.sim.reinfect(amount=max(20, int(self.row_initial.real_value() * 0.2)))
        self.refresh_all()

    def update_zoom(self):
        percent = self.zoom_slider.value()
        self.zoom_lbl.setText(f"{percent}%")
        self.map_widget.set_zoom(percent / 100.0)

    def update_speed(self):
        v = self.speed_slider.value()
        mapping_text = {1: "0.25x", 2: "0.5x", 3: "1.0x", 4: "2.0x"}
        mapping_ms = {1: 800, 2: 450, 3: 200, 4: 90}
        self.speed_value_lbl.setText(mapping_text[v])
        self.timer.setInterval(mapping_ms[v])


    # -----------------------------------------------------
    # LOOP
    # -----------------------------------------------------
    def run_step(self):
        if not self.running:
            return

        if self.sim.day >= self.sim.max_days:
            self.running = False
            return

        p_contagio = self.row_contagio.real_value()
        dias_rec = int(self.row_recuperacion.real_value())
        p_muerte = self.row_muerte.real_value()

        self.sim.step(
            p_contagio=p_contagio,
            dias_recuperacion=dias_rec,
            p_muerte=p_muerte
        )
        self.refresh_all()

    # -----------------------------------------------------
    # REFRESH
    # -----------------------------------------------------
    def refresh_all(self):
        self.map_widget.set_data(self.sim.grid)
        self.day_lbl.setText(f"Día / Iteración:  {self.sim.day} / {self.sim.max_days}")

        s, i, r, m, total = self.sim.stats()

        # Gráfico
        x = np.arange(len(self.sim.history_s))
        self.curve_s.setData(x, self.sim.history_s)
        self.curve_i.setData(x, self.sim.history_i)
        self.curve_r.setData(x, self.sim.history_r)
        self.curve_m.setData(x, self.sim.history_m)
        self.plot.setXRange(0, max(10, self.sim.max_days))
        ymax = max(10, total)
        self.plot.setYRange(0, ymax)

        # Cards principales
        self._update_card(self.card_s, s, total, 0)
        self._update_card(self.card_i, i, total, 0)
        self._update_card(self.card_r, r, total, 0)
        self._update_card(self.card_m, m, total, 0)
        self.card_v.update_values("0", "0.0%")

        # Summary
        peak = max(self.sim.history_i) if self.sim.history_i else 0
        total_infected_ever = r + m + i
        attack_rate = (total_infected_ever / total * 100) if total else 0
        lethality = (m / total_infected_ever * 100) if total_infected_ever else 0

        self.sum_population.value_lbl.setText(f"{total:,}")
        self.sum_density.value_lbl.setText("100.0%")
        self.sum_peak.value_lbl.setText(f"{peak:,}")
        self.sum_attack.value_lbl.setText(f"{attack_rate:.1f}%")
        self.sum_lethality.value_lbl.setText(f"{lethality:.1f}%")
        self.sum_duration.value_lbl.setText(f"{self.sim.max_days} días")

    def _update_card(self, card, value, total, empty):
        percent = (value / total * 100) if total else 0
        card.update_values(f"{value:,}", f"{percent:.1f}%")

# =========================================================
# MAIN
# =========================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MainWindow()
    win.showMaximized()
    sys.exit(app.exec())