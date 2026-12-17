---
title: "Stray-electron escape at coaxial VMI beam stops"
subtitle: "Literature review for a vertical mirror and a mesh-fronted hollow cylinder"
date: "16 December 2026"
---

## Executive Summary

**Yes, closely related studies exist.** Huang and colleagues built a CxVMI with a downstream beam block mounted on a stainless-steel mesh. Figure 2 shows how the block intercepts near-axis electron trajectories. A ShanghaiTech patent from the same group describes an on-axis reflector that sends the beam back upstream. Its embodiment uses a mesh support, whereas the proposed vertical-mirror configuration has no mesh. Both establish close hardware precedent. The publicly accessible portions of Huang’s paper and the patent give no quantitative escape probability for electrons scattered or emitted at the stop. [1] [2]

**The closest quantitative transport precedent** is Silva and colleagues’ simulation of a recessed Faraday collector. They sampled electron backscatter at its surface, propagated emergent particles in the field, and distinguished escape from interception at a neighboring electrode. Calvey and colleagues modeled electron interactions with grids and apertures in a retarding-field analyzer. **The closest VMI background study** is Ladda and colleagues’ experiment, which measured a roughly 99.9% reduction in detector background after a redesign. These studies quantify related effects with different denominators. [4] [5] [6]

I did not find a public study that reports the specified first-mesh bypass fraction or compares it directly with downstream escape from a mesh-free vertical mirror. The literature supports calculating each local escape fraction from individually tracked histories. For laser-induced electrons, report escaping electrons per pulse and, when the surface source is known, the fraction of emitted electrons that escapes. MCP acceptance is a later measurement quantity. [5] [6] [8] [9] [11] [16]

## Introduction

The review treats the two configurations as separate. **Version 1** uses a vertical optical mirror perpendicular to the laser axis. The initiating interaction is electron scattering or laser-induced photoemission at the mirror surface. **Version 2** uses a hollow cylinder with an upstream-facing mouth, an intact front mesh across the opening, and a rear mesh at the closed end. The proposed first model represents the front mesh as one row of parallel wires. Scattered photons reaching the MCP are outside the requested electron count.

The user’s local criterion for version 2 is an incident electron arriving at the first mesh over the opening, reaching the downstream side and bypassing the hollow. Its later arrival at the MCP does not determine whether it counts. For version 1, the analogous surface-generated event starts with an impact or emission at the mirror and continues around the edge to the downstream region. A laser-induced photoelectron is a new electron and has a different source normalization from an incident primary.

## Main Analysis

### 1. Direct coaxial and collinear VMI precedents

Huang et al. show a beam block behind the laser focus. In Fig. 2 it sits on stainless-steel mesh M1 and intercepts near-axis trajectories. Their SIMION figure illustrates focusing from an extended launch region. The abstract reports a simulated energy resolution of 0.3% near 60 eV, and resolution measured at 11.5 eV of 5.5%. Both are spectral resolution metrics. The publicly accessible AIP preview and figures give no evidence that electrons were relaunched from stop or mesh impacts and counted as escapes. Full article text was unavailable in the sources verified for this review. [1]

ShanghaiTech’s CN119804620B describes an on-axis reflector that returns the laser upstream. Its detailed embodiment uses a 10 mm diameter, 0.3 mm thick gold-coated silica reflector on 316L mesh. These dimensions describe the patent device, and the dimensions, materials and mounting in the proposed mirror remain project inputs. Huang and Liao appear in both the paper and patent. They represent one hardware lineage. The patent’s stated mesh transmission and energy resolution quantify different outcomes from electron escape. [1] [2]

Li et al. provide an independent CxVMI comparison. Their assembly uses a bore in the MCP and phosphor to admit the beam. Their Fig. 5 gives simulated signal and background images. The simulated background is produced by gas ionization in a broader region along the beam axis. The study illustrates how a CxVMI field transports different source populations onto a detector. It does not supply an electron–surface interaction model for a solid stop. [3]

Anwar, Wieland and Drescher used an internal XUV block in the field-free region of a forward-collinear VMI. Anwar’s thesis documents the shadow of a thin copper stop in a neon electron image. This directly demonstrates geometric loss of intended signal in a related instrument. The shadow is a different observation from the population of electrons emitted or scattered at the block, and the stop is in a different field region from a stop mounted near the extractor. [17]

### 2. Experimental evidence for hardware-origin electrons

Ladda et al. collected laser-on, target-free detector images with matched detector conditions and traced representative electrode-born electrons. Their changes included electrode thickness and aperture geometry that limit the number of illuminated surfaces and intercept emitted electrons, plus baffles and window changes. The electrode changes alone lowered the highest pixel of their normalized background image to under 5% of the baseline maximum. The complete redesign reduced the reported background by about 99.9% relative to the initial instrument. These numbers are comparative detector-background measurements. [4]

The accepted article also estimates about four background electrons at the detector per \(10^{12}\) incident pulse photons at 197 nm, and about two per \(10^{14}\) photons at 263 nm. This is a useful published example of normalization by laser input. The denominator is photons through the apparatus. It does not isolate incident photons at one wire or mirror, the surface emission yield, or the fraction of emitted electrons that passes the local downstream boundary. A comparable target-free measurement in the proposed CxVMI would validate the optical background of the whole configuration. [4]

Kurahashi et al. observed an additional TOF background after replacing a lens stack with two retarding meshes. They attributed it to emission following electron impacts on the mesh. The attribution is an experimental interpretation, and the paper gives no corresponding mesh escape probability. Its stated 90% open area per screen is an optical/geometric specification. The result supports treating the front mesh as a possible source rather than simply applying its open fraction. [7]

Seah’s work on hemispherical analyzers includes a mesh-covered recess that reduced scattered flux by about a factor of three in a particular modification. The report also uses an electron beam reflected by a biased sample to diagnose unwanted scattering. More recently, Laverock and Fox modeled and measured internal analyzer scatter using energy-dependent detector spectra. Their observables characterize detector contamination and analyzer transmission. Together they show that geometry and electron optics can materially change the detected background, even if the state of the original sample is held fixed. [12] [14]

### 3. Quantitative precedents for escape from grids and collectors

Silva et al. modeled a recessed Faraday collector using SIMION. At a surface hit, the incoming electron’s energy and incidence angle determine the sampled backscatter event. An emergent electron is assigned a new energy and direction and propagated through the vacuum field. The authors describe less than 1% of backscattered electrons escaping their cup over 220–500 V. The residual escapers strike a neighboring inner electrode away from the diagnostic collector. Their result is particularly relevant as a method because it explicitly distinguishes a local escape from a measurement background. The biased collector and its incoming ensemble differ from the two CxVMI stops. [5]

Cantero et al. give a comparable mathematical decomposition for a Faraday cup. They calculate lost electrons per incident ion using the secondary-emission yield times the probability that an emitted electron is lost, averaged over its launch distribution. Their definition of loss includes departures and hits on other internal components. Using the same structure with a local downstream scoring boundary would preserve the distinction between surface production and passage around the CxVMI stop. [11]

Calvey et al. model apertures, grids and collector surfaces in a retarding-field analyzer. They compute direct and secondary contributions separately as a function of incident angle and energy and compare their model with bench calibration. The example curves in Fig. 5 include incident electrons at 1, 11, 101 and 311 eV. Their method is the closest verified precedent for coupling a finite grid geometry to probabilistic surface interactions and electron optics. Their curves concern a specific analyzer’s collector response. [6]

KATRIN provides an independent example of separating emitted yield, calculated arrival probability, and detector efficiency. That analysis uses particle tracking with sampled energy and angle to connect surface sources to the detector. The magnetic transport and gamma-induced source differ from CxVMI. The distinction between production, transport and detected counts remains transferable. Pierron et al. address repeated impacts and recapture in patterned recesses. Their work supports modeling what happens *inside* a recess. For the requested first-mesh metric, a history that entered the hollow would be tracked in a separate class even if it later escapes. [15] [16]

### 4. Surface data needed for mirror and mesh calculations

Furman and Pivi give a probabilistic surface model that separates elastic reflection of the original electron, rediffused currents, and production of true secondary electrons. They fit example spectra for copper and stainless steel. A first calculation may isolate the elastic channel to match the design discussion. If more channels are added, tag the original electron separately from any newly created electron. A primary escape probability is bounded by one per incident primary, while emitted-electron yield is an expected count and can include multiple electrons from one event. A convenient generic angular law should be treated as an assumption when the result is sensitive to very oblique outgoing directions. [5] [10] [18]

Use energy and angle **at impact**. An electron born at a given gas-phase kinetic energy may be accelerated or decelerated before reaching the surface. Low-energy material data become a key limitation if the impact energy is below 100 eV. Akbari’s measured backscatter compilation begins at 0.1 keV. Werner reviews the limitations of low-energy reflection and emission modeling. A tabulated total coefficient cannot by itself predict what fraction clears a particular edge, since escape depends on the distribution of outgoing energies and directions. [5] [10] [13] [18]

Ye et al. directly used VMI to measure electron emission from a planar gold film driven by 45 fs, 800 nm pulses at grazing incidence, finding a four-photon process under those conditions. That makes laser-induced emission from a metal optical surface a measured precedent. It does not fix the yield of a normal-incidence CxVMI mirror, for which coating, surface condition, wavelength, spot size, intensity and polarization matter. Armano et al. separately modeled absorbed UV light and transport of photoelectrons in LISA Pathfinder, then compared the resulting apparent yield with experiment. That work illustrates why surface emission and transport probability are separate calibration targets. [8] [9]

## Synthesis & Insights

### The escape count and the detector count answer different questions

| Quantity | Numerator | Denominator |
|---|---|---|
| Primary bypass fraction | Original electrons that reach the local downstream region outside the stop. For the cylinder, they must bypass the hollow. | Original electrons entering a defined upstream scoring region over the stop footprint. |
| Escape conditional on a surface hit | Escaping original electrons with a tagged front-wire or mirror-face impact. | Original electrons that hit that surface. |
| Laser-induced escape yield | Newly emitted electrons that cross the local downstream boundary. | Incident photons at the specified reference location, or laser pulses. Separately calculate the fraction of emitted electrons that escape if the emission yield is known. |
| Detected stray fraction | Detected stray-electron counts in the selected image region and gate. | All detected electron counts in that same region and gate. |

For the cylinder, record arrival over the mouth, wire contact history, and whether the path entered the hollow. Under the stated criterion a collision-free path can count if it arrives within the qualified opening footprint, clears the mesh and bypasses the hollow. Report such paths next to the subset that scatters from a wire. A path entering the hollow and returning should have its own tag. For the mirror, tag impact on the reflective face and distinguish surface-generated escape from geometric misses. The same upstream ensemble and scoring footprint give a defensible comparison across the two versions. Assign a crossing to a unique particle history and avoid counting repeated crossings as several escaped primaries. [5] [6] [10] [11] [16]

The source terms can be combined on a common scale of expected stray electrons per pulse. Add the number of eligible primaries per pulse times their escape probability to the number of laser-induced surface electrons per pulse times their escape probability averaged over launch conditions. A multiphoton source is generally easier to compare per pulse at a stated fluence than via a single yield per photon across changing fluence. A subsequent MCP calculation or calibration folds in downstream acceptance and detection response. [4] [8] [9] [11] [16]

### Geometry tests that can verify the first calculation

For a vertical mirror in a purely axial field, the ideal normal specular path reverses axial velocity and has zero transverse motion. It cannot clear the edge along that path. Oblique primaries, a transverse scattering or emission component, or off-axis fields allow different outcomes. A simple check for a reflective surface at \(z=0\) and uniform downstream acceleration \(a_z\) is that an electron reflected upstream with \(v_z<0\) recrosses the plane at \(t=-2v_z/a_z\), with transverse displacement \(v_\perp t\). This is a derived check for geometry and signs. It does not predict an escape fraction without an outgoing distribution. [5] [10]

For the 1D mesh model, sweep arrival position over one wire pitch, include the actual wire radius and a distinct boundary for the hollow opening, and score what happens after the last wire collision. The cross-section can display repeated impacts on adjacent wires. A single cross-section needs an explicit assumption to represent out-of-plane angles or a woven grid. Use the same opening and downstream reference locations for geometry-only controls and with material scattering activated. [6] [10] [15]

## Limitations

The closest CxVMI hardware sources document blockage, geometry and spectral performance. The full Huang article could contain information outside the accessible AIP preview. The historical and contemporary rates quoted above use different launch populations, materials, fields and counting boundaries. Neither a 99.9% VMI image reduction nor less than 1% escape from a particular biased collector should be transferred into the CxVMI design as a supplied coefficient. [1] [2] [4] [5]

Laser-on, target-off data isolate the part of the background that is present without a target. Target-on minus target-off can retain both genuine gas photoelectrons and scattering driven by those electrons. Absolute attribution then needs an independent control or a constrained transport model. The proposed definition is a trajectory-based local criterion. Detector data are best used to validate detector predictions rather than to equate a measured background with the local fraction. [4] [7] [12] [16]

## Recommendations

1. **Calculate local escape before detector acceptance.** Define the upstream acceptance footprint, the downstream surface and the hollow entrance. Preserve separate counters for collision-free bypass, scattered original electrons and newly emitted electrons. Report the primary per-incoming and per-impact fractions.
2. **Use the published calculation structure.** Follow Silva and Calvey by advancing particles to first impact, sampling a physically justified outgoing state and continuing through further impacts. Test absorbing surfaces, known reflection directions and boundary-crossing logic before sampling uncertain material kernels. [5] [6] [10] [11]
3. **Specify the optical source independently.** Record projected laser spot, wavelength, pulse width and pulse energy at the stop, actual coating or wire surface, and operating potentials. Use matched laser-on/target-off and dark controls as a detector-level check. Report escaped photoelectrons per pulse and, when supported by calibration, the fraction conditional on emission. [4] [8] [9]
4. **Check material validity at the calculated impact energies.** Sweep plausible energy and angular distributions, especially where material-specific measurements are sparse. Record how sensitive the result is to the chosen distribution as well as the sampling uncertainty. [5] [10] [13] [18]

## Bibliography

[1] Huang et al. (2025). "A co-axial velocity map imaging spectrometer for polarization-driven ionization." Review of Scientific Instruments 96, 063301. [Publisher preview and figures](https://www.researchgate.net/publication/392331730_A_co-axial_velocity_map_imaging_spectrometer_for_polarization-driven_ionization) · [DOI](https://doi.org/10.1063/5.0268267).

[2] ShanghaiTech University (2025). "A high-resolution coaxial velocity imaging device." CN119804620B. [Description and claims](https://eureka.patsnap.com/patent/CN119804620B) · [Chinese patent record](https://patents.google.com/patent/CN119804620B/zh).

[3] Li et al. (2018). "A co-axial velocity map imaging spectrometer for electrons." AIP Advances 8, 115308. [Full text](https://www.academia.edu/37767792/A_co_axial_velocity_map_imaging_spectrometer_for_electrons) · [DOI](https://doi.org/10.1063/1.5046192).

[4] Ladda et al. (2025). "Velocity map imaging spectrometer optimized for reduction of background electrons from scattered UV light." Review of Scientific Instruments. [Accepted manuscript](https://www.uni-kassel.de/fb10/index.php?eID=dumpFile&f=41926&t=f&token=b02cbce064f939d8ac2ac055f87c0279ca6a6341) · [DOI](https://doi.org/10.1063/5.0279984).

[5] Silva, Bundaleski and Teodoro (2024). "Cylindrical hot cathode ionisation gauge – The concept and simulations." Vacuum 219, 112701. [Full text](https://research.unl.pt/ws/portalfiles/portal/82702116/Cylindrical_hot_cathode_ionisation_gauge.pdf) · [DOI](https://doi.org/10.1016/j.vacuum.2023.112701).

[6] Calvey et al. (2014). "Measurement and modeling of electron cloud in a field free environment using retarding field analyzers." Physical Review Special Topics – Accelerators and Beams 17, 061001. [Full text](https://arxiv.org/pdf/1402.7110) · [DOI](https://doi.org/10.1103/PhysRevSTAB.17.061001).

[7] Kurahashi et al. (2021). "Design and characterization of a magnetic bottle electron spectrometer for time-resolved extreme UV and X-ray photoemission spectroscopy of liquid microjets." Structural Dynamics 8, 034303. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC8195612/) · [DOI](https://doi.org/10.1063/4.0000107).

[8] Ye et al. (2018). "Velocity-Map Imaging for Emittance Characterization of Multiphoton Electron Emission from a Gold Surface." Physical Review Applied 9, 044018. [Full text](https://arxiv.org/abs/1707.06472) · [DOI](https://doi.org/10.1103/PhysRevApplied.9.044018).

[9] Armano et al. (2018). "Precision charge control for isolated free-falling test masses: LISA Pathfinder results." Physical Review D 98, 062001. [Full text](https://arxiv.org/pdf/1807.02435) · [DOI](https://doi.org/10.1103/PhysRevD.98.062001).

[10] Furman and Pivi (2002). "Probabilistic model for the simulation of secondary electron emission." Physical Review Special Topics – Accelerators and Beams 5, 124404. [Full text](https://www.classe.cornell.edu/~critten/cesrta/ecloud/doc/furmanpivi.pdf) · [DOI](https://doi.org/10.1103/PhysRevSTAB.5.124404).

[11] Cantero et al. (2016). "Design of a compact Faraday cup for low energy, low intensity ion beams." Nuclear Instruments and Methods in Physics Research A 807, 86–93. [Repository record](https://repositoriosdigitales.sicyt.gob.ar/vufind/Record/CONICETDig_3217fca0693cf174ab80ac505d7f3b2d) · [DOI](https://doi.org/10.1016/j.nima.2015.09.096).

[12] Laverock and Fox (2026). "Quantitative Model of Internal Analyzer Scattering in a Hemispherical Electron Analyzer and Its Application to Improve the Accuracy of the Transmission Function." Surface and Interface Analysis 58, 456–470. [Article](https://analyticalsciencejournals.onlinelibrary.wiley.com/doi/abs/10.1002/sia.70069) · [DOI](https://doi.org/10.1002/sia.70069).

[13] Akbari (2023). "A comprehensive open-access database of electron backscattering coefficients for energies ranging from 0.1 keV to 15 MeV." Medical Physics. [DOI](https://doi.org/10.1002/mp.16604).

[14] Seah (1993). "Scattering in electron spectrometers, diagnosis and avoidance. I. Concentric hemispherical analysers." Surface and Interface Analysis 20, 865–875. [NPL report](https://eprintspublications.npl.co.uk/1513/1/DMM70.pdf) · [DOI](https://doi.org/10.1002/sia.740201102).

[15] Pierron et al. (2018). "Effect of rectangular grooves and checkerboard patterns on the electron emission yield." Journal of Applied Physics 124, 095101. [Full text](https://arxiv.org/abs/1903.09489) · [DOI](https://doi.org/10.1063/1.5028216).

[16] KATRIN Collaboration (2019). "Gamma-induced background in the KATRIN main spectrometer." European Physical Journal C 79, 807. [Full text](https://link.springer.com/article/10.1140/epjc/s10052-019-7320-4).

[17] Anwar, Wieland and Drescher (2020). "A THz streak camera based on a highly efficient velocity map imaging spectrometer in collinear geometry." Measurement Science and Technology 31, 035901. [Companion thesis, Chapter 5](https://ediss.sub.uni-hamburg.de/bitstream/ediss/8002/1/Dissertation.pdf#page=70) · [DOI](https://doi.org/10.1088/1361-6501/ab4e4a).

[18] Werner (2023). "Electron beams near surfaces: the concept of partial intensities for surface analysis and perspective on the low energy regime." Frontiers in Materials 10. [Full text](https://www.frontiersin.org/journals/materials/articles/10.3389/fmats.2023.1202456/full).

## Methodology Appendix

Public materials were searched through 16 December 2026. Web and scholarly queries covered CxVMI, collinear VMI, laser beam stops, optical reflectors, mesh-induced electron background, retarding analyzers, recessed collectors, low-energy surface reflection and laser photoemission. Follow-up searches used article titles, DOIs, figures, cited references and patent identifiers. Original research, publisher figures, author manuscripts and the patent text took priority. Direct hardware and methodological precedents were compared by their initiating particle, region counted and denominator. Independent evidence was used to cross-check the separate roles of surface generation, transport and detector acceptance. Access limitations are reported where they affect a negative finding. The accompanying source and evidence ledgers preserve the locations supporting the principal claims.
