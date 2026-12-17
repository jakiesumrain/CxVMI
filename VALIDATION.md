# Scientific review of CxVMI 0.2.0

**Use the output to estimate local escape under the stated assumptions.** Tracking ends at the beam stop. Predicting counts at a detector also requires source rates, downstream transport and detector acceptance. The checks below verify the numerical model. No experimental calibration was available for this review.

## What the fractions measure

- The primary denominator counts first forward arrivals with transverse radius below the opening radius. The arrival plane is the mirror face or the upstream edge of the wire layer. These planes differ by one wire radius. The same launch can qualify for one geometry only.
- A primary can clear the mesh and rim without a collision. The main fraction includes this case. Use `escape_per_impacted_eligible` to condition on at least one wire or rim impact. A primary outside the opening that scatters into the downstream region remains ineligible.
- The secondary denominator counts initially left-going electrons emitted from illuminated metal. The model samples sites uniformly over visible projected metal area, then resamples direction at each site until it points left and out of the metal. This assumes equal left-going yield per unit projected area. The calculation omits the fraction of laser power transmitted through gaps and the absolute photoelectron yield.
- At each collision the code samples the same elastic probability independently. The default 10% is a user assumption. The predicted fractions depend on the angular distribution even at fixed probability.

## Independent checks

The [validation tests](tests/test_validation.py) run with the rest of the test suite.

1. **Specular mirror.** At first impact let the radius be ρ, the positive axial speed be w, the transverse speed be u and the acceleration be a. The flight time back to the plane is 2w/a. Motion from the point source makes the transverse displacement radial. Each return adds 2uw/a to ρ. Thus an eligible primary with u > 0 needs j = ⌈(R − ρ)a/(2uw)⌉ reflections to clear the disk. Its survival probability is pʲ. Midpoint integration over 200,000 isotropic launch cosines gives **9.12235%** conditional escape. Doubling the resolution twice gives **9.12242%** at 800,000 points. Both lie inside the seed 42 Monte Carlo interval of 8.6848% to 9.5256%.
2. **Square grid.** For perpendicular incidence on an interior cell, the transmitted area fraction is (1 − diameter/pitch)². For 0.1 mm wires on a 0.4 mm pitch, 900 of 1,600 equally spaced rays passed, exactly 56.25%. The test also checks each blocked ray's first contact against the circular cross section. This benchmark excludes the rim and oblique incidence.
3. **Accelerated contact.** A separate test works backwards from a known oblique hit on each wire family. It checks the solver's time and normal. The curved side equation is quartic in time. The solver brackets entry within the finite wire's bounding box and bisects 42 times. A pure tangent without entry does not count. The plotted samples play no part in collision detection.
4. **Repeated returns.** At 100 V/mm and 0.0001 eV, a 0.00000001 mm upstream shift per reflection artificially added 0.000001 eV per return. The earlier mirror calculation reached about 0.000299 eV after 200 impacts. Restarting at contact now conserves energy within 10⁻¹⁰ eV in this test on both a mirror and a wire. This is a numerical stress test.
5. **Censoring.** With the collision limit set to one and perfect reflection, 85 of 500 seed 42 primaries reached the mirror, and all 85 were unresolved. Their sample range is 0% to 100%. In general, k confirmed escapes and m eligible unresolved histories give bounds [k/N, (k+m)/N]. These bounds do not measure sampling uncertainty.

## Repeated runs and sensitivity

Run the following command with each seed and law in the table. Each stop uses 100,000 primary launches and 25,000 secondary launches. The settings file selects a square grid, 2 mm radial rim, 10 eV for both sources, 10 V/mm and a 10% elastic probability.

```powershell
uv run --locked python -m cxvmi simulate --config simulation-inputs.json --primaries 100000 --secondaries 25000 --seed 42 --scatter-law specular
```

| Law | Seed | Mirror primary | Grid primary | Mirror secondary | Grid secondary |
|---|---:|---:|---:|---:|---:|
| Specular | 42 | 1,635 / 17,974 | 250 / 17,987 | 115 / 25,000 | 0 / 25,000 |
| Specular | 43 | 1,645 / 18,082 | 247 / 18,084 | 104 / 25,000 | 0 / 25,000 |
| Specular | 44 | 1,631 / 18,012 | 254 / 18,021 | 111 / 25,000 | 0 / 25,000 |
| Diffuse cosine | 42 | 1,813 / 17,974 | 349 / 17,987 | 4 / 25,000 | 0 / 25,000 |

No histories reached the collision limit. All observed primary escapes involved at least one impact. Switching the angular law changed the grid primary estimate from 1.390% to 1.940% at seed 42. Mirror secondary escape changed from 0.460% to 0.016%. Measure or constrain the surface law before using these differences for design decisions.

Across the three specular runs, zero grid secondary escapes in 75,000 launches gives a two-sided 95% Wilson upper endpoint of 0.00512%. A zero count cannot establish zero probability. Wilson intervals describe sampling uncertainty for a fixed model. Runs with the same seed share random draws, so their individual intervals do not give an interval for the difference.

## Limits and reproducibility

The field is uniform everywhere. The model omits field distortion near conducting surfaces, other electrodes, space charge and magnetic fields. It uses nonrelativistic motion, fixed launch energies and smooth cylinders that overlap at crossings. Real wire weave, surface texture, energy loss and energy-dependent scattering need additional inputs. The wall is an annular front face. Every electron entering the hollow is assumed lost. There is no simulation of cavity returns or the rear mesh.

The guide retains a historical parallel-wire, zero-wall reference. Its four counts were reproduced with the corrected solver. Saved paths can differ at the last displayed digits because surface restarts changed. Version 0.2.0 also separates random streams for negative seeds, which could previously coincide. Save the model version, settings, seed and result together when comparing runs.
