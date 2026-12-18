import logging

import numpy as np
from scipy.optimize import curve_fit

from ..utils.utils import find_max_indices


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

    @staticmethod
    def gaussian(
        x: np.ndarray,
        amplitude: float,
        mu: float,
        sigma: float
    ) -> np.ndarray:
        """Evaluate a Gaussian function.
        
        Args:
            x: Array containing values for which to evaluate the Gaussian.
            amplitude: Amplitude value.
            mu: Mean (expected value).
            sigma: Standard deviation.

        Returns:
            An array containing the Gaussian evaluated at the values in `x`.
        """
        return amplitude * np.exp(-0.5 * ((x - mu) / sigma)**2)

    def gaussian_shape_similarity(
        self,
        data: np.ndarray,
        background: float
    ) -> float:
        """Calculate the Gaussian Shape Similarity (GSS).
        
        The GSS is calculated as the uncentered R^2 of a least-squares Gaussian 
        fit to the peak with a freely optimized amplitude. This is equivalent
        to the squared cosine similarity between the experimental and fitted
        peak intensities.

        The GSS measures the agreement between an chromatographic peak and its 
        least-squares fitted Gaussian. Values range from 0 to 1, with higher 
        values indicating better agreement.

        Interpretation: a GSS value of 0.8 means that 80% of the squared peak
        signal is explained by the Gaussian, while 20% is unexplained.

        Args:
            data: 2D NumPy array containing baseline-corrected chromatogram
                data. Retention times in the first column, intensities in the
                second column.
            background: Background value of the chromatogram.
        
        Returns:
            Gaussian Shape Similarity, or `np.nan` if the peak data are 
            invalid or Gaussian fitting fails.
        """
        # Get data inside specified window.
        times = data[:, 0]
        intensities = data[:, 1]

        low_idx = np.searchsorted(
            times,
            self.time - self.integration_window,
            side="left"
        )
        high_idx = np.searchsorted(
            times,
            self.time + self.integration_window,
            side="right"
        )

        # Center retention times around the expected retention time
        # to improve numerical stability during fitting.
        x = times[low_idx:high_idx] - self.time 
        y = intensities[low_idx:high_idx]

        # Validate peak data
        if len(y) < 4:
            self.logger.info(
                f"GSS calculation failed for {self.name!r}: insufficient data points"
            )
            return np.nan

        if not np.isfinite(background):
            self.logger.info(
                f"GSS calculation failed for {self.name!r}: non-finite background"
            )
            return np.nan

        # Use background-subtracted intensities.
        y = y - background

        if not np.all(np.isfinite(y)):
            self.logger.info(
                f"GSS calculation failed for {self.name!r}: non-finite intensities"
            )
            return np.nan

        amplitude = np.max(y)

        if amplitude <= 0:
            self.logger.info(
                f"GSS calculation failed for {self.name!r}: no positive intensities"
            )
            return np.nan

        # Scaling intensities should improve numerical stability.
        y = y / amplitude

        # Initial parameter estimates:
        # - Amplitude 1 because y-values were normalized
        # - Mean at x-value for which y has a maximum
        # - Standard deviation of half the integration width, based on the
        #   assumption that the full integration window encompasses about
        #   four standard deviations of the Gaussian.
        p0 = (
            1.0,
            x[np.argmax(y)],
            self.integration_window / 2
        )

        # Parameter bounds.
        bounds = (
            # Lower bounds for amplitude, mu and sigma.
            # `np.finfo(float).eps` is the smallest positive floating point
            # number that can be represented. Don't use zero because that
            # could lead to division by zero.
            (0, -self.integration_window, np.finfo(float).eps),
            # Upper bounds for amplitude, mu and sigma
            (np.inf, self.integration_window, np.inf)
        )

        # Fit Gaussian.
        try:
            params, _ = curve_fit(
                f=self.gaussian,
                xdata=x,
                ydata=y,
                p0=p0,
                bounds=bounds
            )
        except (RuntimeError, ValueError) as exc:
            self.logger.info(
                f"GSS calculation failed for {self.name!r}: Gaussian fitting failed ({exc})"
            )
            return np.nan

        y_fit = TargetPeak.gaussian(x, *params)

        # Calculate residual and uncentered total sum of squares.
        rss = np.sum((y - y_fit)**2)
        tss = np.sum(y**2)

        # Calculate Gaussian Shape Similarity as uncentered R^2.
        gss = 1.0 - rss / tss

        if not np.isfinite(gss):
            self.logger.info(
                f"GSS calculation failed for {self.name!r}: non-finite GSS value."
            )
            return np.nan

        # A negative GSS indicates that the fitted Gaussian describes the data
        # worse than a horizontal line at zero intensity.
        # GSS below `-1e-10` are rejected to still allow for small floating-
        # point errors of GSS values that are actually zero.
        if gss < -1e-10:
            self.logger.info(
                f"GSS calculation failed for {self.name!r}: Gaussian fit worse than zero-signal model."
            )
            return np.nan

        # The lower bound ensures that very small negative values (as a result
        # of floating-point errors) are returned as zero.
        return float(max(gss, 0.0))

    def quantify(
        self,
        data: np.ndarray,
        background: float,
        noise: float
    ) -> dict:
        """Determine the background-subtracted peak area, total background, 
        retention time residual, signal-to-noise and Gaussian Shape Similarity.
        
        The retention time residual is calculated as the difference
        between the observed and expected retention time. The observed 
        retention time is the time at which the highest local maximum within 
        the integration window is detected. For a flat apex, use the time of
        the first sample on the plateau.

        The S/N is calculated using the intensity of the peak at the apex, 
        wich is taken to be the highest local maximum in the specified 
        integration range.

        The area of the peak is calculated using trapezoidal integration.
        The total background is calculated as the chromatogram background 
        values (as determined by the NOBAN algorithm) multiplied by the
        retention time range.
        The background-subtracted peak area is calculated by subtracting
        the total background from the raw peak area.

        The Gaussian Shape Similarity (GSS) is calculated by...

        Args:
            data: 2D NumPy array containing the chromatogram data.
            background: Background value of the chromatogram.
            noise: Noise value of the chromatogram.
        
        Returns:
            A dictionary containing background-subtracted peak area, total
            background, signal-to-noise, retention time residual and GSS score. 
            If no local maximum could be found in the specified time range, all 
            values are `np.nan`.
        """
        # Initialize results dictionary.
        results = {
            "area_background_subtracted": np.nan,
            "total_background": np.nan,
            "sn": np.nan,
            "time_residual": np.nan,
            "gss": np.nan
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

        max_indices = find_max_indices(intensities)
        if not max_indices:
            self.logger.warning(
                f"No local maximum could be determined for peak {self.name}. "
                "Returning NaN for area, S/N and GSS."
            )
            return results

        # Calculate background-subtracted peak areas.
        # Because the boundaries of the specified integratio window can fall
        # between samples, both boundary intensities are linearly interpolated
        # to use the full requested width.
        window_start = self.time - self.integration_window
        window_end = self.time + self.integration_window
        if window_start < data[0, 0] or window_end > data[-1, 0]:
            # TODO: Proper error/warning message.
            return results
        
        integration_times = np.concatenate(
            ([window_start], times, [window_end])
        )
        integration_intensities = np.interp(
            integration_times, data[:, 0], data[:, 1]
        )
        area = np.trapezoid(y=integration_intensities, x=integration_times)
        total_background = background * (window_end - window_start)

        if not np.isfinite(area):
            self.logger.warning(
                f"Area calculation for {self.name} returned a non-finite value. "
                "Returning NaN for area, S/N and GSS."
            )
            return results
        if not np.isfinite(total_background):
            self.logger.warning(
                f"Non-finite background value for peak{self.name}. "
                "Returning NaN for area, S/N and GSS."
            )
            return results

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

        # Determine GSS
        results["gss"] = self.gaussian_shape_similarity(data, background)

        return results
