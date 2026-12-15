![Experimental](https://img.shields.io/badge/status-experimental-yellow)

# SweetSuite
SweetSuite is a program for processing LC-MS and MS-only 
glycoproteomics data. It is based on [LaCyTools](https://github.com/Tarskin/LaCyTools) 
and on [MassyTools](https://github.com/Tarskin/MassyTools).
The software provides options for retention time alignment (LC-MS mode) and for 
targeted quantitation of (glyco)peptides and glycans in both LC-MS and MS-only data.

***Note:*** *This software is still in an experimental stage.*

- [USING SWEETSUITE](#using-sweetsuite)
    - [Retention time alignment](#retention-time-alignment)
    - [LC-MS analyte quantitation](#lc-ms-analyte-quantitation)
    - [MS-only analyte quantitation](#ms-only-analyte-quantitation)
    - [Data output](#data-output)
    - [Viewing .xy spectra](#viewing-xy-spectra)
- [INSTALLATION](#installation)
- [SYSTEM REQUIREMENTS](#system-requirements)
- [CREDITS](#credits)
    - [Copyright notice](#copyright-notice)
    - [Third-party assets](#third-party-assets)

## USING SWEETSUITE

### Update notifications

On startup, SweetSuite checks GitHub for a newer published release in the
background. **Get latest version** opens that release in your browser; updates
are downloaded and installed manually. Checks use HTTPS and send no research
data or user identifiers. GitHub receives ordinary connection information,
including your public IP address. If the check cannot complete, SweetSuite
continues without a warning.

To suppress a release notification, select **Don't remind me again for this
version** and click **Ignore**. The version is saved in `.ignoreupdate` beside
the executable (in the project root when running from source). A newer release
will prompt again. Delete this file to restore reminders for the ignored
version. The application directory must be writable to save this preference.

***Note:*** *A more extensive user guide may be written in the future.*

For LC-MS data, raw data files should be converted to mzXML format using 
[ProteoWizard MSConvert](https://proteowizard.sourceforge.io/).
<br>(*Recommended settings: 32-bit encoding precision, use zlib compression,
remove zero samples.*)

For MS-only data, provide `.xy` files. These are simple text files 
with two columns, the first column containing *m/z* values and the second
column containing intensities. 

SweetSuite offers options for retention time alignment and for quantitation of analytes. 
Both are optional and can be skipped by simply not uploading an alignment file or an analytes file (see below).

Alignment and quantitation are performed using algorithms very similar to those in LaCyTools
(see the [publication](https://pubs.acs.org/doi/10.1021/acs.jproteome.6b00171) for details).
See also the [GlYcoLISA protocol](https://www.nature.com/articles/s41596-024-00963-7)
for an explanation of how LaCyTools is used for glycosylation analysis of antigen-specific IgG.

When hovering over settings in the GUI, tooltips with short descriptions are displayed.

### Retention time alignment
Download the alignment template `.xlsx` file from the Toolbar
(`File → Templates → Alignment list`). In this file, enter at least five *m/z* 
values and their expected retention times in the *mz* and *time* columns.

By default, the time window and S/N cut-off shown in the GUI are used for all 
alignment features. You can override these defaults per feature by filling in 
the `mz_window`, `time_window`, and `sn_cutoff` columns.

Use the `required` column to mark features that must be present for a successful 
alignment (typically those with the earliest and latest retention times). 
If the extracted ion chromatogram of a required feature does not meet the S/N 
cut-off, alignment will fail for that mzXML file. 

After alignment, SweetSuite generates a PDF with the alignment fits 
(see the LaCyTools publication for details) and writes new, aligned mzXML files.

Below is an example of a valid alignment file:

|   mz      |  time   | mz_window | time_window | sn_cutoff | required |
|:---------:|:-------:|:---------:|:-----------:|:---------:|:--------:|
| 933.0388  | 109.4   |           |             |           |    x     |
| 987.0564  | 108.4   |           |             |           |          |
| 1084.0882 | 108.4   |           |             |           |          |
| 868.3579  | 188.5   |           |             |           |          |
| 922.3755  | 186.5   |           |             |           |          |
| 976.3931  | 185.4   |           |             |           |          |
| 593.827   | 310.8   |           |             |    9      |    x     |


### LC-MS analyte quantitation
Download the analytes template `.xlsx` file from the Toolbar
(`File → Templates → Analyte list`) and fill in at least the following columns: 
`analyte`, `charge_min`, `charge_max`, `time`, and `time_window`.

Entries in `analyte` must be constructed from the `.block` files in the blocks 
folder. For example, the analyte `IgGI1H3N4F1` consists of one `IgGI` block, 
three `H` blocks, four `N` blocks, and one `F` block. Block files can be 
organized in subdirectories within the blocks folder; the entire folder is 
scanned recursively.

`charge_min` and `charge_max` define the charge states in which each analyte 
will be quantified. Always specify the numerically lowest charge as `charge_min`
and the highest as `charge_max`. For negative ions, for example, use `-2` and
`-1` and select `proton_loss` as the charge carrier to model proton removal.
Reported m/z values remain positive for either polarity.
`time` and `time_window` define the retention time range
for generating sum spectra, where the range is [`time` ± `time_window`].

To specify potential calibrants, place an `x` in the calibrant column.
You can override the *m/z* quantitation window for individual analytes by 
entering a value in the `mz_window` column.

In the GUI, select the appropriate **charge carrier** from the *Charge carrier* 
dropdown (e.g. `proton`, `sodium`, `potassium`). You can optionally also select a 
**mass modifier** from the *Mass modifier (optional)* dropdown. A mass modifier 
represents a structural addition to the analyte — for example a water loss or a 
derivatisation reagent. Any `.block` file that contains `mass_modifier: 1` will 
appear in this list. Both the charge carrier's and the modifier's masses and 
elemental compositions are taken into account when computing theoretical 
isotopologue distributions.

After you load the analyte list into SweetSuite, an interactive table appears 
where you can enable or disable calibration and adjust the calibrant S/N cut-off
for each retention time range. For each mzXML file, calibrants that pass the
S/N cut-off are pooled across all enabled retention time ranges. SweetSuite fits
one global calibration from this pool and applies it to every enabled sum
spectrum in that file. If fewer than the configured minimum number of
calibrants pass the cut-offs, calibration and quantitation fail for that file.
When quantitation is finished, SweetSuite creates an Excel file containing all results.

Below is an example of a valid analytes list:

|  analyte         | charge_min | charge_max | mz_window | calibrant |  time  | time_window |
|:---------------:|:----------:|:----------:|:---------:|:---------:|:------:|:-----------:|
| IgG1H3N4F1      |     2      |     3      |           |     x     |  69    |     10      |
| IgG1H4N4F1      |     2      |     3      |           |     x     |  69    |     10      |
| IgG1H5N4F1      |     2      |     3      |           |           |  69    |     10      |
| IgG1H4N4F1S1    |     2      |     3      |           |           |  69    |     10      |
| IgG1H5N4F1S1    |     2      |     3      |           |     x     |  69    |     10      |
| IgG1H5N4F1S2    |     2      |     3      |           |     x     |  69    |     10      |
| IgGIV1H5N4F1    |     2      |     3      |   0.04    |           | 109    |     10      |
| IgGIV1H4N4F1S1  |     2      |     3      |   0.04    |           | 109    |     10      |
| IgGIV1H5N4F1S1  |     2      |     3      |   0.04    |           | 109    |     10      |
| IgGIV1H5N4F1S2  |     2      |     3      |   0.04    |           | 109    |     10      |

### MS-only analyte quantitation
SweetSuite also supports processing of MS-only data 
without chromatographic separation (MS-only mode). In this mode, raw data should 
be provided as `.xy` files.

To activate MS-only mode, simply leave the `time` and `time_window` columns 
**completely empty** for all analytes in your analytes list. SweetSuite will 
automatically detect this and switch to MS-only mode. A green indicator 
("Mode: MS-only") will appear in the GUI.

In MS-only mode:
- Retention time alignment is disabled (not applicable without chromatography).
- The sum spectrum resolution setting is disabled.
- The calibration table for time-based settings is hidden.
- Calibration is still available: if you specify calibrants in your analyte list, 
  they will be used for mass calibration across all analytes.

Below is an example of a valid MS-only analytes list:

|  analyte         | charge_min | charge_max | mz_window | calibrant |  time  | time_window |
|:---------------:|:----------:|:----------:|:---------:|:---------:|:------:|:-----------:|
| IgG1H3N4F1      |     2      |     3      |           |     x     |        |             |
| IgG1H4N4F1      |     2      |     3      |           |     x     |        |             |
| IgG1H5N4F1      |     2      |     3      |           |           |        |             |
| IgG1H4N4F1S1    |     2      |     3      |           |           |        |             |
| IgG1H5N4F1S1    |     2      |     3      |           |     x     |        |             |
| IgG1H5N4F1S2    |     2      |     3      |           |     x     |        |             |

**Note:** You cannot mix LC-MS and MS-only data within the same analyte list. 
Either all rows must have retention time information, or all rows must have empty 
`time` and `time_window` columns.

**Advanced:** As an alternative to uploading an analytes list, it is also possible to 
upload a reference file (the `*_analytes_ref.xlsx` file generated in a previous batch run) 
directly. When a reference file is detected, the reference generation step is skipped. 
The reference file contains a `charge_carrier` and a `mass_modifier` column that record 
which carrier and modifier were used when the file was generated.

### Data output
After analyte quantitation, an `xlsx` file is generated with results stored
in the "Data" tab. The used settings are listed in separate tabs. 
The "Data" tab contains for each file the following outputs per analyte and per charge state:
- `isotopic_fraction`: <br>Fraction of the theoretical isotopic pattern that was integrated.
- `total_area_background_subtracted`: <br>Summed background-subtracted areas of all isotopic peaks (or summed background-subtracted peak heights when *Use peak heights* is enabled — see Advanced settings).
- `mass_error_ppm`: <Br>Mass error in parts-per-million of the most abundant isotopic peak.
    Calculated as `(observed m/z - exact m/z) / (exact m/z) × 1e6`.
- `isotopic_pattern_quality` (IPQ): <Br>A measure for the quality of the isotopic pattern.
    For each isotopic peak, the absolute difference between the expected
    relative area and the observed relative area is taken. The resulting
    absolute differences are then summed to yield the IPQ. 
- `signal_to_noise`: <br>Signal-to-noise (S/N) of the most abundant isotopic peak.
- `total_area`: <br>Summed total areas (or peak heights) of all isotopic peaks without background subtraction.
- `total_background`: <br>Summed background values of all isotopic peaks.
- `total_noise`: <br>Summed noise of all isotopic peaks.

*Note*: an Excel worksheet can contain $2^{20}$ rows, including its header row.
When the output contains more than 1,048,575 data rows, it is therefore split
across multiple sheets labeled `Data1`, `Data2`, etc.

**Advanced settings** (accessible via the toolbar) provide additional quantitation options:
- *Use quadratic quantitation m/z window* — applies a charge-state-dependent quadratic m/z window instead of the fixed global window. The window is defined by three terms of the form *coeff* × 10^*exp*, covering the (m/z)², (m/z), and constant contributions respectively. The effective window is: `a·(m/z)² + b·(m/z) + c` where each coefficient is entered as a significand and an integer exponent.
- *Use peak heights instead of areas for quantitation* — replaces trapezoidal quantitation with the maximum intensity in the quantitation m/z window for each isotopic peak. Background subtraction then uses the average background intensity instead of the background area.
- *Save sum spectra as .xy files* — writes each quantitated (and, where applicable, calibrated) mass spectrum to a tab-delimited `.xy` file inside a dedicated `xy_<timestamp>/` subdirectory in the batch folder. In MS-only mode, files are only written when at least one calibrant is present.
- *Plot required m/z corrections in calibration figures* — displays the required
  m/z correction (`exact m/z - observed m/z`) instead of the mass error in ppm
  on the calibration plots.

### Viewing .xy spectra
A spectrum viewer is available under `Tools → View '.xy' mass spectrum`. Select up to ten `.xy` files to compare in one plot. After selecting the files, an interactive Plotly Express plot opens in a Qt dialog inside the application. Each spectrum has its own color and a filename in the legend, on a white background, with `m/z` and `Intensity` axes. Use the Plotly toolbar to zoom, pan, reset the view, or save an image. The plot displays at most 10,000 points per spectrum, preserving the minimum and maximum in each bucket. Zooming and panning resample the visible range from the original data so finer detail becomes available as you zoom in.

## INSTALLATION
**Microsoft Windows**

- *Recommended*
    - Click on the latest release in the sidebar and download the attached `SweetSuite.zip` file. 
    - Extract the contents of the ZIP file to a folder on your computer.
    You should now have an EXE file and a "blocks" folder in the same directory.
    - Double click the EXE file to run SweetSuite.

- *Alternative*
    - Install [Python 3.14](https://www.python.org/downloads/) on your
    computer.
    - Click on the latest release in the sidebar and download
    `Source code.zip`.
    - Extract the contents of the ZIP file to a folder on your computer.
    - Double-click `SweetSuite.bat`. This will automatically install
    required dependencies and then run the program.

**macOS**: Not tested.

**Linux**: Not tested.

## SYSTEM REQUIREMENTS
16 GB of RAM is recommended.

When performing retention time alignment, ensure you have enough free disk space to create new aligned mzXML files. 
For example, if you have 10 GB of mzXML files, you will need at least 10 GB of additional empty space to generate the aligned versions.

## CREDITS
### Copyright notice
Copyright © 2025 Steinar Gijze <br>
*Center for Proteomics and Metabolomics, 
Leiden University Medical Center,
The Netherlands*

### Third-party assets
Code in this project is partially based on [LaCyTools](https://github.com/Tarskin/LaCyTools) (2016) 
and on [MassyTools](https://github.com/Tarskin/MassyTools) (2015), 
both created by Bas Jansen and released under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0).

Icons in this project are sourced from [Google Material Icons](https://fonts.google.com/icons), 
released under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0). 
The icons are located in `sweet_suite/gui/assets/google-material-icons/`, along with the LICENSE file.
