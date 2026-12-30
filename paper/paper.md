---
title: 'PyCFAST: a Python interface for the CFAST fire simulation software'
tags:
  - Python
  - fire simulation
  - fire safety engineering
  - CFAST
  - parametric study
authors:
  - given-names: Benoît
    surname: Wygas
    orcid: 0009-0009-0570-4641
    corresponding: true
    affiliation: 1
affiliations:
  - name: Orano, France
    index: 1
    ror: "05ek91318"
date: 23 December 2026
bibliography: paper.bib
header-includes:
  - \usepackage{booktabs}
  - \usepackage{listings}
  - \usepackage{xcolor}
  - \lstset{language=Python, basicstyle=\small\ttfamily, keywordstyle=\color{blue!70}\bfseries, stringstyle=\color{red!60}, commentstyle=\color{green!50!black}\itshape, showstringspaces=false}
---

# Summary

The Consolidated Fire and Smoke Transport (CFAST) [@CFAST_technical] is a two-zone fire model. It divides each room of a building into a hot upper layer and a cooler lower layer, and computes how temperature, smoke and gas concentrations evolve in these layers during a fire defined by the user. CFAST is developed by the National Institute of Standards and Technology (NIST) and is one of the most widely used fire models in the fire safety engineering community. It is a long-established fire modeling software written in Fortran and traditionally run through its graphical interface (CEdit) [@CFAST_users]. This reliance on a GUI can make large parametric studies, automation, and reproducibility cumbersome.

`PyCFAST` is a Python interface to CFAST, providing an easy-to-use Python programming interface for building and running fire scenarios without relying on its graphical interface. It allows researchers and engineers to automate CFAST runs, build and modify input files programmatically, execute simulations, and analyze results using the broader Python ecosystem.

# Statement of need

A 2021 survey of fire engineering practitioners carried out for the SFPE Foundation [@wade2021fire] identified CFAST as one of the most widely used fire modeling tools in the field, ranking among the top ten software programs reported by respondents. It is the second most mentioned fire model, after Fire Dynamics Simulator (FDS) [@FDS_technical].

The same survey highlights two recurring gaps and needs expressed by practitioners. First, respondents reported that the use of fire models was inefficient due to time-consuming pre- and post-processing of inputs and outputs, and expressed a need for easier-to-use software with improved presentation of results. One respondent called for a transition from spreadsheets to "web-based or Python-based tools with nicer outputs", and two others asked for more interactive outputs in Python. Second, when asked how to improve CFAST itself, one respondent suggested the "automation of risk assessment with multiple distributed input values", and the survey identifies probabilistic models for quantitative risk assessment as a future need.

`PyCFAST` directly addresses these needs by exposing the CFAST fire model as a Python interface. Users can construct simulation scenarios programmatically, execute CFAST in batch, and analyze results within the broader Python scientific ecosystem [@Harris2020; @reback2020pandas]. This removes the friction of using the graphical interface, or writing custom scripts that reimplement input file generation.

\begin{figure}[h!]
\centering
\begin{minipage}[c]{0.45\textwidth}
  \centering
  \includegraphics[width=\textwidth]{images/cedit-compartments-tab.png}
\end{minipage}%
\hspace{1em}
\begin{minipage}[c]{0.50\textwidth}
  \begin{lstlisting}[language=Python]
from pycfast import Compartment

room = Compartment(
    id="Comp 1",
    width=3.6,
    depth=2.4,
    height=2.4,
)
  \end{lstlisting}
\end{minipage}
\caption{The CFAST graphical interface (CEdit) alongside its
  \texttt{PyCFAST} equivalent for defining a compartment.}
\label{fig:cedit-vs-pycfast}
\end{figure}

# State of the field

Because CFAST is computationally inexpensive compared to CFD-based fire models such as FDS [@FDS_technical], it is particularly well suited to generate data for large parametric studies, sensitivity analyses, and machine learning applications in fire safety engineering. The use of CFAST for large-scale data generation in research has grown considerably in recent years, driven by two main application areas: probabilistic fire risk assessment in the nuclear industry and machine-learning–based modeling of fire phenomena (flashover prediction). The selected studies in \autoref{tab:stateoffield} show that they frequently require from thousands to hundreds of thousands of CFAST simulations.

To respond to this demand, two tools are mainly used to automate CFAST. **CData** [@CData] is the official Monte Carlo simulation utility distributed with CFAST. It is widely used in the research community notably across the *flashover* family of studies [@Fu2021AAAI; @WANG2021103341; @TAM2022105258; @TAM2023119899; @FAN2023103849]. However, CData is focused on Monte Carlo input generation and execution. It is driven by input files and has no Python API, which makes it hard to use within Python workflows such as surrogate modeling or optimization.

Another tool called **RAVEN** [@osti_1784874] is commonly used in the nuclear safety community [@WORRELL2019128; @osti_1632319; @FARAJPOUR2026114956]; it is a domain-agnostic uncertainty quantification and machine learning framework developed at Idaho National Laboratory. It natively supports surrogate modeling, sensitivity analysis, and optimization, but it has no built-in CFAST interface. For example, Worrell [-@Worrell2017Thesis] wrote a Python class inheriting from RAVEN's `CodeInterfaceBase` that hardcodes the CFAST input file construction. A third tool, Aamks [@Krasuski2021Aamks], runs batches of CFAST and evacuation simulations for fire risk assessment [@KRASUSKI2022103491]. Other researchers wrote their own Python scripts to generate the input files [@Buffington2020; @Reneke2019; @Aghabozorgi2026].

Below is a summary of the literature that used CFAST to generate large-scale data, categorized by task, number of simulations, and coupling tool used.

\newpage

| Date | Authors | Task | Simulations | Coupling tool |
|--------|----------------|:------------------------|:------:|:--------------:|
| 2019 | Worrell et al. [-@WORRELL2019128] | Regression | 675k | RAVEN |
| 2019 | Reneke et al. [-@Reneke2019] | Uncertainty Quantification | 57.5k+ | Custom Python |
| 2020 | Biersdorf et al. [-@osti_1632319] | Sensitivity analysis | 5k+ | RAVEN |
| 2021 | Buffington et al. [-@Buffington2020] | Regression | 20k | Custom Python |
| 2021 | Fang et al. [-@FANG2021103469] | Classification | 6k | — |
| 2021–2022 | Kou et al. [-@KOU2021103310; -@KOU2022105310] | Classification + Regression | 970–2.6k | CData (2022) |
| 2022 | Krasuski et al. [-@KRASUSKI2022103491] | Uncertainty Quantification + Sensitivity analysis | 8k | Aamks |
| 2021–2023 | Tam, Fu et al. [-@Fu2021AAAI; -@WANG2021103341; -@TAM2022105258; -@Tam2023_synthetic; -@TAM2023119899; -@FAN2023103849] | Classification + Regression | 4.8k–110k | CData |
| 2024 | Yang et al. [-@fire7020053] | Classification | 4.8k | CData |
| 2024 | Singh, Jang et al. [-@SINGH20243717; -@JANG20241256] | Regression + Sensitivity analysis | 11k–12k | — |
| 2024 | Bui, Sakurahara et al. [-@Sakurahara2024_probabilistic] | Sensitivity analysis + Uncertainty Quantification | 40k+ | RAVEN |
| 2024–2026 | Lázaro, González-Alvear et al. [-@Lazaro2024SMiRT; -@GONZALEZALVEAR2026100559] | Regression + Uncertainty Quantification | 6k–26k | Custom MATLAB |
| 2025 | Alkhatib, Sakurahara et al. [-@ALKHATIB2025111237] | Sensitivity analysis + Regression | 230k | — |
| 2026–2027 | Zhang, Heo, Ho et al. [-@ZHANG2026104006; -@HEO2026103862; -@HO2026104626] | Regression + Sensitivity analysis | 6k | — |
| 2026 | Chen, Sakurahara [-@CHEN2026111869] | Classification | 20k | — |
| 2026 | Farajpour et al. [-@FARAJPOUR2026114956] | Uncertainty Quantification | 10k | RAVEN |
| 2026 | Batikh et al. [-@BATIKH2026112333] | Generative modeling | 16k | Custom |
| 2026 | Kim et al. [-@forecast8040071] | Classification + Regression | 2k | — |
| 2026 | Aghabozorgi et al. [-@Aghabozorgi2026] | Regression | 16.5k | Custom Python |

: Selected studies using CFAST for large-scale data generation. ^[A more detailed literature review is available in the `PyCFAST` repository: <https://github.com/bewygs/pycfast/tree/main/paper/literature_review.md>.] \label{tab:stateoffield}

Most of the studies in \autoref{tab:stateoffield} that name their analysis software rely on Python frameworks such as PyTorch, TensorFlow, SALib, or pandas for surrogate modeling, sensitivity analysis, and post-processing of CFAST results. This is consistent with the wide use of Python in scientific computing.

Nevertheless, users should ensure that the scenarios stay within CFAST's validated domain [@CFAST_validation; @NUREG1824_v5], as synthetic data produced outside the model validation range may not represent real fire behavior.

# Software design

From a technical perspective, `PyCFAST` exposes the CFAST Fortran namelist input format as a Python API that fits naturally into the Python ecosystem, especially for conducting large parametric studies where thousands of simulations need to be generated. Instead of hardcoding the input file, as in Worrell's RAVEN interface [@Worrell2017Thesis], `PyCFAST` exposes an object-oriented programming interface that directly reflects the structure of CFAST input files.

Each type of CFAST input (compartments, vents, fires, devices, materials, simulation settings) is represented by dedicated Python classes that validate their own state. A central `CFASTModel` object aggregates all components and manages their interactions.

Below is an example of a CFAST input file from the CFAST verification suite:

\begin{lstlisting}[basicstyle=\tiny\ttfamily, breaklines=true, breakatwhitespace=true, stringstyle=, keywordstyle=, commentstyle=]
&HEAD VERSION = 7600, TITLE = 'CFAST Simulation' /
 
!! Scenario Configuration 
&TIME SIMULATION = 900 PRINT = 60 SMOKEVIEW = 15 SPREADSHEET = 1 / 
&INIT PRESSURE = 101325 RELATIVE_HUMIDITY = 50 INTERIOR_TEMPERATURE = 20 EXTERIOR_TEMPERATURE = 20 /
&MISC  MAX_TIME_STEP = 1.9 / 
 
!! Material Properties 
&MATL ID = 'Steel' MATERIAL = 'Steel', 
      CONDUCTIVITY = 54 DENSITY = 7850 SPECIFIC_HEAT = 0.465, THICKNESS = 0.0015 EMISSIVITY = 0.9 /
 
!! Compartments 
&COMP ID = 'Comp 1'
      DEPTH = 5 HEIGHT = 5 WIDTH = 5 SHAFT = .TRUE.
      CEILING_MATL_ID = 'Steel' CEILING_THICKNESS = 0.0015 WALL_MATL_ID = 'Steel' WALL_THICKNESS = 0.0015 FLOOR_MATL_ID = 'Steel' FLOOR_THICKNESS = 0.0015
      ORIGIN = 0, 0, 0 GRID = 50, 50, 50 /
 
!! Fires 
&FIRE ID = 'CO'  COMP_ID = 'Comp 1', FIRE_ID = 'CO_Fire'  LOCATION = 2.5, 2.5 / 
&CHEM ID = 'CO_Fire' CARBON = 1 CHLORINE = 0 HYDROGEN = 4 NITROGEN = 0 OXYGEN = 0 HEAT_OF_COMBUSTION = 50000 RADIATIVE_FRACTION = 0.35 / 
&TABL ID = 'CO_Fire' LABELS = 'TIME', 'HRR' , 'HEIGHT' , 'AREA' , 'CO_YIELD' , 'SOOT_YIELD' , 'HCN_YIELD' , 'HCL_YIELD' , 'TRACE_YIELD'  /
&TABL ID = 'CO_Fire', DATA = 0, 0, 0, 0.36, 0.1, 0, 0, 0, 0 /
&TABL ID = 'CO_Fire', DATA = 1, 10, 0, 0.36, 0.1, 0, 0, 0, 0 /
&TABL ID = 'CO_Fire', DATA = 100, 10, 0, 0.36, 0.1, 0, 0, 0, 0 /
&TABL ID = 'CO_Fire', DATA = 101, 0, 0, 0.36, 0.1, 0, 0, 0, 0 /
 
!! Devices
&DEVC ID = 'Targ 1' COMP_ID = 'Comp 1' LOCATION = 2.5, 2.5, 4.9 TYPE = 'PLATE' MATL_ID = 'Steel' SURFACE_ORIENTATION = 'CEILING'
     TEMPERATURE_DEPTH = 0.00075 DEPTH_UNITS = 'M' /
 
&TAIL /
\end{lstlisting}

Validation is enforced at two levels. At the component level, each object validates its fields whenever a component is created or modified, for example a `Fire` with a negative heat of combustion or a `Compartment` with a zero width raises an error immediately. At the model level, `CFASTModel` checks component dependencies, for example materials referenced in compartment surfaces or devices must exist in the model, fire placements must reference valid compartments, and so on. This two-stage approach ensures that invalid configurations are caught early, before any simulation is run.

The `CFASTModel` class is designed to make it easy to update and iterate over simulation configurations. Methods `add()` and `update_*_params()` return a new model instance rather than mutating the existing one, so users can safely update parameters or add components inside a loop to generate large batches of scenarios.

`PyCFAST` also comes with a `parse_cfast_file` function that reads existing CFAST `.in` files with `f90nml` [@Ward2019] and reconstructs a full `CFASTModel` from them, allowing users to load and modify their own input files already created with CEdit without having to rewrite them from scratch.

Finally, `PyCFAST` does not bundle a precompiled CFAST binary. An early version (0.1.2) distributed precompiled binaries, but this proved difficult to maintain across platforms and CFAST versions. Users instead specify the path to their local CFAST installation, or rely on automatic resolution via the `$CFAST` environment variable or system `PATH`. This keeps the library lightweight and decouples it from CFAST's release cycle.

# Research impact statement

The studies catalogued in \autoref{tab:stateoffield} collectively ran over one million CFAST simulations, yet had no common Python interface to rely on. Some researcher used CData, RAVEN or Aamks, others wrote their own Python or MATLAB scripts, and about a third do not report how the runs were automated. Moreover, `PyCFAST` comes with a test suite that reads the input files of NIST's CFAST verification and validation suites [@CFAST_validation], writes them back, runs them, and checks that CFAST's output is unchanged. This tests the fidelity of the interface, not the fire physics, which remains the role of CFAST's own verification and validation. It also includes reproducible examples covering the most common workflows in the literature like data generation, sensitivity analysis, surrogate modeling, and parallel execution, it is available at <https://pycfast.org/examples>.

# AI usage disclosure

GitHub Copilot (with Claude 4.5) and Claude Code (Claude 4.6 to 5.6) were used to develop `PyCFAST` and to prepare this paper.

For the software, they helped write parts of the code, the tests, the continuous integration and the documentation, including the example figures. Claude Code was also used to find bugs in the package, by comparing it with the CFAST source code and user's guide. The author made the design decisions, decided which reported bugs to fix, and reviewed the AI-assisted changes, with particular attention to the source code of the package.

For the paper, the author first compiled the bibliography manually. Claude Code was then used to find relevant articles that had been missed, to look for errors in the literature review by comparing it with the cited studies and to suggest rewordings. The author checked each proposed correction against its source before accepting it, and selected all the references.

# Acknowledgements

`PyCFAST` was developed with the support of Orano. The author acknowledges the CFAST development team at the National Institute of Standards and Technology (NIST) for their ongoing efforts in maintaining and improving the CFAST fire modeling software.

# References
