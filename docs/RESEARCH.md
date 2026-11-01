# Research context and scientific limits

## Evidence and scope

This is an abstract oscillator laboratory, not a fitted model of human dance.
No new empirical result or research novelty is claimed. Literature summaries below
separate theoretical knowledge, source inspection, and questions requiring review.
The two requested human-dance papers have not been read in full in this build:
publisher/index access returned HTTP 403 under the environment's network policy.
Do not cite this application as a validation or reproduction of their findings.

## Coupled phase oscillators on networks

Established background: Kuramoto phase oscillators reduce rhythmic systems to
phases with sinusoidal interactions. Network topology, frequency heterogeneity,
normalization, and coupling strength all affect synchronization. The graph
Laplacian determines *local* linear relaxation at the identical-frequency,
unforced synchronous state with symmetric couplings; this does not imply a
universal global synchronization threshold for heterogeneous or forced systems.

Reference: Arenas, Díaz-Guilera, Kurths, Moreno & Zhou (2008),
“Synchronization in complex networks,” *Physics Reports* 469, 93–153,
[DOI 10.1016/j.physrep.2008.09.002](https://doi.org/10.1016/j.physrep.2008.09.002).
This is established background, not a full-text source verified in this session.
The specific local results used here are independently derived and tested in
MATHEMATICAL_AUDIT.md and test_engine.py.

## Multisensory group dancing

Requested source: “Multi-person and multisensory synchronization during group
dancing” (2019). Full text and bibliographic details remain to be verified.
Physical contact and vision are modeled here as additive symmetric networks;
shared music is an external drive. These are modeling assumptions. This application
does not establish that the biological pathways are additive, instantaneous,
sinusoidal, equal across dancers, or independent of attention and expertise.
No effect size, sample size, or experimental finding from the paper is asserted.

## Geometry of interpersonal synchrony

Requested source: “The geometry of interpersonal synchrony in human dance”
(2024). Full-text review and bibliographic verification remain outstanding.
A scalar phase abstracts away body shape, spatial orientation, multi-joint
coordination, and the way a movement phase is extracted from observations.
The floor uses geometric phase glyphs only. It neither reconstructs nor validates
the geometric representations used in this paper. Graph geometry and body-motion
geometry are distinct concepts.

## Periodic and asymmetric musical forcing

Phase-difference forcing gives an Adler-type relative-phase equation for an
isolated oscillator. The locking condition |omega−Omega|<F follows from a stable
fixed point, as derived in the audit. Accent forcing instead multiplies a smooth
von Mises envelope by a chosen phase-response curve. No claim is made that this
Z models a measured human phase response. The seven-unit 2+2+3, 2+3+2 and 3+2+2
patterns specify onset intervals; they are not labeled as authentic named dances.
Belt-hold formations and Hungarian folk dance motivate questions about contact,
visual coordination and musical grouping, not validated choreography presets.

Potential hypothesis: at equal envelope RMS and the same cycle period, accent
placement may change finite-time phase relations in this model. This would be a
numerical observation requiring a sweep, not evidence about a dance tradition.
The regular pattern has four units; comparing equal cycle periods with seven-unit
patterns changes the unit pulse rate. Inspect both definitions before comparing.

## Reservoir forecasting

Reference: Pathak et al. (2018), “Model-Free Prediction of Large Spatiotemporally
Chaotic Systems from Data: A Reservoir Computing Approach,” *Physical Review
Letters* 120, 024102,
[DOI 10.1103/PhysRevLett.120.024102](https://doi.org/10.1103/PhysRevLett.120.024102).
Known background reference; its full text was not fetched in this session.
Reservoir computing uses a fixed recurrent nonlinear feature system and a trained
readout. The implementation here is original, small, and has no dependency on
Reservoir Topology Lab. Its fixed settings do not establish optimal performance.
Persistence and ridge autoregression are necessary comparators. Within-trajectory
forecasting does not establish transfer across networks, forcing, or people.
Circular error is used for phase targets, and scalers are fit on past data only.

## Dataset documentation actually inspected

- [AIST++ official API README](https://github.com/google/aistplusplus_api): inspected
  through raw.githubusercontent.com. It describes 2D/3D keypoints, cameras, SMPL
  motion annotations, reconstruction and visualization. These are richer than a
  scalar phase and would require a separately validated phase-extraction pipeline.
- [AIOZ-GDANCE official README](https://github.com/aioz-ai/AIOZ-GDANCE): inspected.
  It identifies Le et al., “Music-Driven Group Choreography,” CVPR 2023, and describes
  music-aligned group motion. Its abstract reports 16.7 hours, seven dance styles,
  and sixteen music genres; these are the authors' descriptions, not measured here.
  The README specifies a non-commercial scientific research license. Our MIT
  license does not extend to that dataset, media, models, or software.

Only documentation was retrieved. No datasets, body models, audio, video, or
third-party source implementations are included, downloaded, or required.
Inspect current license terms and obtain appropriate permissions before future use.

## Remaining scientific limitations

No conduction delays, biomechanics, time-varying attention, stochastic phase noise,
spatial occlusion, empirical parameter fitting, or authentic choreography rules.
Visual links are prescribed rather than inferred from positions. Natural-frequency
variation is sampled once, not driven by measured tempo adaptation. Observed
finite-window coherence or high PLV cannot establish long-term locking. A single
seed is not an uncertainty estimate. Linear stability predictions apply only
under the assumptions in the audit. Forecast results are synthetic-data diagnostics.

Before describing this as an empirically grounded human-dance research tool,
complete full-text review of the requested 2019/2024 papers and validate the
phase mapping, channel assumptions, musical interpretation and parameters
against appropriately licensed observations. No such validation is claimed here.
