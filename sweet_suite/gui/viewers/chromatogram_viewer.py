"""LC-FLD chromatogram viewer using the Designer form and an embedded Plotly plot."""

import logging
import os

import numpy as np
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs
from PyQt6.QtCore import Qt
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QFileDialog, QGridLayout, QMainWindow, QMessageBox

from ...chromatography.fld_chromatogram import FldChromatogram
from ...chromatography.helpers import parse_fld_txt_file
from ..qtdesigner_files.gui_chromatogram_viewer import Ui_ChromatogramWindow
from .xy_spectrum_viewer import SPECTRUM_COLORS

logger = logging.getLogger(__name__)
_open_viewers = set()

_PLOT_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
html, body { width: 100%; height: 100%; margin: 0; overflow: hidden; }
body { padding: 2px; box-sizing: border-box; }
#chromatogram { width: 100%; height: 100%; }
</style></head>
<body><div id="chromatogram"></div></body></html>
"""


def _load_chromatogram(filepath):
    """Read a raw LC-FLD export or a two-column aligned text file."""
    try:
        data = parse_fld_txt_file(filepath)
    except (OSError, ValueError, StopIteration):
        pass
    else:
        if data.ndim == 2 and len(data) >= 2:
            return data

    data = np.loadtxt(filepath, ndmin=2)
    if data.shape[0] < 2 or data.shape[1] != 2 or not np.isfinite(data).all():
        raise ValueError("Expected at least two rows of finite retention times and intensities.")
    return data


class ChromatogramWindow(QMainWindow):
    """Keep controls native and embed Plotly in the bottom widget."""

    def __init__(self, parent=None, *, fld_ui=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.ui = Ui_ChromatogramWindow()
        self.ui.setupUi(self)
        launch_size = self.size()
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.CustomizeWindowHint
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        if parent is not None:
            self.setWindowIcon(parent.windowIcon())
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        self._fld_ui = fld_ui
        self._raw_chromatograms = []
        self._figure = None
        self._plot_ready = False
        self.plot_view = QWebEngineView(self.ui.plotContainer)
        self._profile = QWebEngineProfile(self)
        self.plot_view.setPage(QWebEnginePage(self._profile, self.plot_view))
        self.ui.plotContainer.layout().addWidget(self.plot_view)
        self.plot_view.loadFinished.connect(self._initialize_plot)
        self.plot_view.setHtml(_PLOT_HTML)

        self.ui.pushButton_open_chromatogram.clicked.connect(self.open_chromatograms)
        self.ui.pushButton_correct_baselines.setEnabled(False)
        self.ui.pushButton_correct_baselines.clicked.connect(self.apply_baseline_correction)
        self._apply_resizable_layout()
        self.setMinimumSize(launch_size)
        self.resize(launch_size)

    def _apply_resizable_layout(self):
        """Keep the controls at their designed size and let the plot expand."""
        ui = self.ui
        ui.pushButton_open_chromatogram.setFixedSize(
            ui.pushButton_open_chromatogram.size())
        ui.pushButton_correct_baselines.setFixedSize(
            ui.pushButton_correct_baselines.size())
        ui.path_chromatograms.setFixedHeight(ui.path_chromatograms.height())
        layout = QGridLayout(ui.centralwidget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(9)
        layout.addWidget(ui.pushButton_open_chromatogram, 0, 0,
                         Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(ui.pushButton_correct_baselines, 1, 0,
                         Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(ui.path_chromatograms, 0, 1, 2, 1)
        layout.addWidget(ui.plotContainer, 2, 0, 1, 2)
        layout.setColumnStretch(1, 1)
        layout.setRowStretch(2, 1)

    def open_chromatograms(self):
        """Select FLD text files, list their paths and plot them."""
        filepaths, _ = QFileDialog.getOpenFileNames(
            self, "Open chromatograms", "", "Text files (*.txt)",
        )
        if not filepaths:
            return

        chromatograms, errors = [], []
        for filepath in filepaths:
            try:
                data = _load_chromatogram(filepath)
            except Exception:
                logger.exception("Failed to load chromatogram: %s", filepath)
                errors.append(filepath)
                continue
            chromatograms.append((filepath, data))
        if errors:
            QMessageBox.warning(
                self, "Could not open chromatograms",
                "The following files could not be read as LC-FLD chromatograms.\n\n"
                + "\n".join(errors),
            )
        if not chromatograms:
            return

        self.ui.path_chromatograms.clear()
        self.ui.path_chromatograms.addItems([path for path, _ in chromatograms])
        self._raw_chromatograms = chromatograms
        self.plot_chromatograms(chromatograms)
        self.ui.pushButton_correct_baselines.setEnabled(self._fld_ui is not None)

    def apply_baseline_correction(self):
        """Correct the loaded chromatograms with the current LC-FLD settings."""
        if not self._raw_chromatograms or self._fld_ui is None:
            return

        settings = self._fld_ui
        start_time = settings.roi_start.value()
        end_time = settings.roi_end.value()
        peak_width = settings.peak_width.value()
        corrected = []
        for path, data in self._raw_chromatograms:
            try:
                chromatogram = FldChromatogram(
                    name=os.path.basename(path),
                    data=data,
                    start_time=start_time,
                    end_time=end_time,
                    peak_width=peak_width,
                )
                roi = chromatogram.data_roi
                if len(roi) < 2:
                    raise ValueError("The retention time range must contain at least two data points.")
                if not np.isfinite(roi).all():
                    raise ValueError("The selected range contains non-finite values.")
                chromatogram.correct_baseline()
            except Exception as exc:
                logger.exception("Failed to correct chromatogram baseline: %s", path)
                QMessageBox.warning(self, "Could not correct baseline", f"{path}\n\n{exc}")
                return
            corrected.append((path, chromatogram.data_baseline_corrected))
        self.plot_chromatograms(corrected, yaxis_title="Baseline-corrected intensity")

    def plot_chromatograms(self, chromatograms, *, yaxis_title="Intensity"):
        """Overlay chromatograms, each in its own color."""
        basenames = [os.path.basename(path) for path, _ in chromatograms]
        figure = go.Figure()
        for index, ((path, data), basename) in enumerate(zip(chromatograms, basenames)):
            figure.add_trace(go.Scatter(
                x=data[:, 0], y=data[:, 1], mode="lines",
                name=path if basenames.count(basename) > 1 else basename,
                line=dict(color=SPECTRUM_COLORS[index % len(SPECTRUM_COLORS)]),
            ))
        figure.update_layout(
            template="simple_white",
            xaxis_title="Retention time (min)", yaxis_title=yaxis_title,
            xaxis_title_font_size=12, yaxis_title_font_size=12,
            legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.2, yanchor="top"),
            margin=dict(l=60, r=20, t=20, b=45), autosize=True,
        )
        self._figure = figure
        self._render_plot()

    def _initialize_plot(self, loaded):
        if not loaded:
            logger.error("Failed to load the LC-FLD plot page")
            return
        # Pass the Plotly bundle separately to avoid Qt's setHtml size limit.
        self.plot_view.page().runJavaScript(get_plotlyjs())
        self._plot_ready = True
        self._render_plot()

    def _render_plot(self):
        if not self._plot_ready or self._figure is None:
            return
        self.plot_view.page().runJavaScript(
            f"{{ const figure = {self._figure.to_json()};"
            "Plotly.react('chromatogram', figure.data, figure.layout, {"
            "responsive: true, scrollZoom: true, displaylogo: false, "
            "displayModeBar: true, modeBarButtonsToRemove: ['toImage']"
            "}); }"
        )


def launch_chromatogram_viewer(parent=None, *, fld_ui=None):
    """Open a non-modal viewer and keep it alive until it is closed."""
    try:
        window = ChromatogramWindow(parent, fld_ui=fld_ui)
    except Exception as exc:
        logger.exception("Failed to create LC-FLD chromatogram viewer")
        QMessageBox.critical(parent, "Error opening chromatogram viewer", str(exc))
        return
    _open_viewers.add(window)
    window.destroyed.connect(lambda *_: _open_viewers.discard(window))
    window.show()
    return window
