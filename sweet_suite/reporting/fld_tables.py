import pandas as pd


def build_quantitation_table(
    results: dict,
    sample_name: str
) -> pd.DataFrame:
    """Build the quantitation table for one chromatogram.

    Args:
        results: Quantitation metrics keyed by peak name.
        sample_name: Filename of the chromatogram.

    Returns:
        Dataframe with one row per peak.
    """
    columns = [
        "sample_name",
        "peak",
        "area_background_subtracted",
        "total_background",
        "sn",
        "time_residual",
        "gss"
    ]
    return pd.DataFrame([
        {
            "sample_name": sample_name,
            "peak": peak,
            **metrics
        }
        for peak, metrics in results.items()
    ], columns=columns)
