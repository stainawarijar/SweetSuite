"""LC-FLD settings page designed in gui_lc_fld.ui."""

import os

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QFileDialog, QWidget

from ..utils import utils
from .qtdesigner_files.gui_lc_fld import Ui_Form


class FldPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)
        self.setup_ui()

    def setup_ui(self) -> None:
        """Apply presentation details owned by the LC-FLD page."""
        self.setup_button_icons()
        self.setup_tooltips()

    def setup_button_icons(self) -> None:
        """Configure icons for controls on this page."""
        icon_path = utils.resource_path(os.path.join(
            "sweet_suite", "gui", "assets", "google-material-icons"
        ))

        self.ui.open_peaks_list.setIcon(QIcon(os.path.join(
            icon_path, "file_open.svg"
        )))
        self.ui.open_alignment_list.setIcon(QIcon(os.path.join(
            icon_path, "file_open.svg"
        )))
        self.ui.open_mzxml_path.setIcon(QIcon(os.path.join(
            icon_path, "folder_open.svg"
        )))
        self.ui.pushButton_delete_peaks.setIcon(QIcon(os.path.join(
            icon_path, "trash.svg"
        )))
        self.ui.pushButton_delete_alignment.setIcon(QIcon(os.path.join(
            icon_path, "trash.svg"
        )))

    def setup_tooltips(self) -> None:
        """Configure tooltips for controls on this page."""
        self.ui.open_peaks_list.setToolTip("Browse")
        self.ui.open_alignment_list.setToolTip("Browse")
        self.ui.open_mzxml_path.setToolTip("Browse")
        self.ui.pushButton_delete_peaks.setToolTip("Clear list")
        self.ui.pushButton_delete_alignment.setToolTip("Clear list")
        self.ui.alignment_time_window.setToolTip(
            "Time window on either side of an alignment peak's\n"
            "expected retention time, used to determine its observed\n"
            "retention time. Can be overwritten for individual peaks\n"
            "in the alignment file."
        )
        self.ui.alignment_min_peaks.setToolTip(
            "Minimum number of alignment peaks to specify in the\n"
            "alignment file and use when aligning a chromatogram.\n"
            "When fewer peaks meet their S/N cut-off, alignment fails\n"
            "for the corresponding sample."
        )
        self.ui.alignment_sn_cutoff.setToolTip(
            "Minimum signal-to-noise required for an alignment peak\n"
            "to be used. Can be overwritten for individual peaks in\n"
            "the alignment file."
        )
        self.ui.roi_start.setToolTip(
            "First retention time included in the region used for\n"
            "baseline correction and alignment. Set before the first\n"
            "peak to be quantified."
        )
        self.ui.roi_end.setToolTip(
            "Last retention time included in the region used for\n"
            "baseline correction and alignment. Set after the last\n"
            "peak to be quantified."
        )
        self.ui.peak_width.setToolTip(
            "Time window used to distinguish chromatographic peaks\n"
            "from baseline variations.\n\n"
            "Choose a value that generously covers the full width of\n"
            "the peaks at their base, rather than their width at half\n"
            "maximum (FWHM). Smaller values may remove genuine peak\n"
            "signal, whereas larger values may leave residual baseline\n"
            "variations."
        )

    def select_raw_folder(self) -> None:
        """Select the raw-data directory independently of the MS page."""
        path = QFileDialog.getExistingDirectory(self, "Select LC-FLD raw data folder")
        if path:
            self.ui.path_mzxml.clear()
            self.ui.path_mzxml.addItem(path)
