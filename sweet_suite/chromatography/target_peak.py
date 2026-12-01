import logging

import numpy as np


class TargetPeak:
    """Represents a peak to quantify in an LC-FLD chromatogram.

    Attributes:
        name (str): Name of the peak.
        time (float): Expected retention time of the chromatographic peak
            apex.
        integration_window (float): Time window in minutes used around the
            expected retention time of the apex for quantifying the peak area.
    """

    def __init__(
        self,
        name: str,
        time: float,
        integration_window: float
    ):
        """
        Initialize an instance of TargetPeak.

        Args:
            name: Name of the peak.
            time: Expected retention time of the chromatographic peak apex.
            integration_window: Time window in minutes used around the
                expected retention time of the apex for quantifying the peak 
                area.
        """
        self.logger = logging.getLogger(self.__class__.__name__)
        self.name = name
        self.time = time
        self.integration_window = integration_window

    def quantify(
        self,
        data: np.ndarray,
        background: float,
        noise: float
    ) -> dict:
        """Determine the background-subtracted peak area, total background, 
        retention time residual, signal-to-noise and Gaussian Peak Quality (GPQ) 
        score.
        
        The retention time residual is calculated as the difference
        between the observed and expected retention time. The observed 
        retention time is the time at which the highest local maximum within 
        the integration window is detected.

        The S/N is calculated using the intensity of the peak at the apex, 
        wich is taken to be the highest local maximum in the specified 
        integration range.

        The area of the peak is calculated using trapezoidal integration.
        The total background is calculated as the chromatogram background 
        values (as determined by the NOBAN algorithm) multiplied by the
        retention time range.
        The background-subtracted peak area is calculated by subtracting
        the total background from the raw peak area.

        Args:
            data: 2D NumPy array containing the chromatogram data.
            background: Background value of the chromatogram.
            noise: Noise value of the chromatogram.
        
        Returns:
            A dictionary containing background-subtracted peak area, total
            background, signal-to-noise, retention time residual and GPQ score. 
            If no local maximum could be found in the specified time range, all 
            values are `np.nan`.
        """
        # Initialize results dictionary.
        results = {
            "area_background_subtracted": np.nan,
            "total_background": np.nan,
            "sn": np.nan,
            "time_residual": np.nan,
            "gpq": np.nan
        }

        # Extract data within integration range.
        start_idx = np.searchsorted(
            data[:, 0],
            self.time - self.integration_window,
            side="left"
        )
        end_idx = np.searchsorted(
            data[:, 0],
            self.time + self.integration_window,
            side="right"
        )
        # TODO: Proper error/warning message
        if start_idx == end_idx:
            return results

        data_window = data[start_idx:end_idx]
        times = data_window[:, 0]
        intensities = data_window[:, 1]

        # Find indices for local maxima.
        max_indices = np.array([
            i for i in range(1, len(intensities) - 1)
            if intensities[i] > intensities[i - 1] and
            intensities[i] > intensities[i + 1]
        ], dtype=int)

        if len(max_indices) == 0:
            self.logger.warning(
                f"No local maximum could be determined for peak {self.name}. "
                "Returning NaN for area, S/N and GPQ."
            )
            return results

        # Calculate background-subtracted peak areas.
        area = np.trapezoid(y=intensities, x=times)
        total_background = background * (times[-1] - times[0])

        results["area_background_subtracted"] = max(0.0, area-total_background)
        results["total_background"] = total_background

        # Pick the local maximum with the highest intensity and calculate S/N.
        max_idx = max_indices[np.argmax(intensities[max_indices])]
        if noise == 0 or not np.isfinite(noise):
            self.logger.warning(
                f"Zero or non-finite noise value for peak {self.name}. "
                "Returning NaN for S/N."
            )
            results["sn"] = np.nan
        else:
            results["sn"] = max(0.0, (intensities[max_idx] - background) / noise)
        
        # Determine the residual retention time.
        results["time_residual"] = times[max_idx] - self.time

        # TODO: Determine GPQ
        results["gpq"] = np.nan

        return results
