# CxVMI stray-electron simulation

A dependency-free Python Monte Carlo simulation for a vertical mirror and a square wire grid in front of a hollow cylinder.

See the [scientific review and numerical checks](VALIDATION.md) for benchmark results, assumptions, and limits. The [literature review](research/cxvmi-stray-electrons/report.md) describes the earlier parallel-wire proposal.

## Run locally

With Python 3.13 and uv available, run these commands from the project directory.

~~~powershell
uv sync
uv run python -m cxvmi simulate --primaries 100000 --secondaries 25000 --seed 42 --output run.json
uv run python -m cxvmi serve
~~~

The `serve` command opens the viewer in your default browser. If port 8765 is unavailable, use `serve --port 18765`. Add `--no-browser` to start the server and open the printed URL yourself. Press Ctrl+C in the terminal to stop the server.

Enter the parameters in **Run settings** and select **Run simulation**. In **Trajectory outcomes**, select **Choose folder** to set a results folder. **Save run** writes a new JSON file there. **Load run** opens the file picker in that folder. The browser remembers the folder for the same viewer address when its storage is available. **Clear** removes the folder setting.

Without a results folder, **Save run** downloads the JSON and **Load run** opens the regular file chooser. These controls also work in browsers without folder access. You can load results from the terminal's `--output` option.

The viewer remembers parameter edits in the current browser, including edits you make before a run. Return to the same viewer address to restore them. **Reset** saves the default settings. For a standalone HTML file, the browser controls whether it allows local storage.

Set **Primary energy** and **Secondary energy** independently in eV. Both default to 10 eV. When you load an older result, the viewer restores the shared launch energy in both fields.

Set **Cylinder wall thickness** to change the radial width of the front rim. The default is 2 mm. Runs saved before the rim model load with 0 mm.

The default wire layout is **Square grid**. Use **y × z (front)** to see both wire families. Earlier mesh runs load with their original **Parallel wires** layout. The terminal option is `--mesh-layout square` or `--mesh-layout parallel`.

The plots support geometry and source selection, radial and Cartesian projections, outcome filters, pan and zoom.
Double-click the plot to restore its fitted view.
An open circle marks each plotted launch point. A filled square in the outcome color marks each endpoint.
The **x × y** and **x × z** views use equal scales by default. Use **1:1 scale** to switch between equal and independent scales.

Select **Simulation guide** in the viewer header to open the model equations and examples in a separate tab.

To package a run as an editable HTML file:

~~~powershell
uv run python -m cxvmi snapshot run.json run.html
~~~

The HTML runs the same Python model in a browser worker. By default, it loads the pinned Pyodide runtime on the first rerun. For offline use, pass `--pyodide-dir` with the extracted Pyodide 0.29.0 runtime files and their `LICENSE` file. The viewer then embeds those files. [Pyodide source and license](https://github.com/pyodide/pyodide/tree/0.29.0)

Keep the guide and reference-run JSON beside the viewer to use its guide link. The snapshot command creates those companion files if they are absent.

For all parameters and units, run:

~~~powershell
uv run python -m cxvmi simulate --help
~~~

If your uv cache is in a restricted folder, place the global no-cache option before the subcommand:

~~~powershell
uv --no-cache run --offline python -m cxvmi serve
~~~

## Use your own inputs

Edit [simulation-inputs.json](simulation-inputs.json), then run:

~~~powershell
uv --no-cache run --offline python -m cxvmi simulate --config simulation-inputs.json --output run.json
~~~

Set `geometry` to `mirror`, `mesh`, or `both`. Set `primaries` and `secondaries` to the number of launches per stop. Use the same `seed` to repeat a run. The `config` object holds the physics and geometry settings. Lengths use mm, launch energy uses eV, and field magnitude uses V/mm. Set `scatter_probability` to a fraction from 0 to 1, such as 0.10 for 10%. Set `scatter_law` to `specular` or `diffuse`.

Omitted keys use the built-in defaults. Explicit command-line flags override values from the file. Use `energy_ev` for primary launches and `secondary_energy_ev` for secondary launches. To set both energies for one run, use the following command.

~~~powershell
uv --no-cache run --offline python -m cxvmi simulate --config simulation-inputs.json --energy-ev 12 --secondary-energy-ev 3
~~~

## Physics and geometry

- The source is at the origin. Primary electrons have one launch energy and isotropic directions in 3D. For a uniform solid angle, the code samples the cosine of the polar angle uniformly in \([-1,1]\).
- The field points along negative \(x\). Electron acceleration points along positive \(x\) and has magnitude \(e|E|/m_e\). Between collisions the code propagates \(x=x_0+v_xt+\tfrac12at^2\), \(y=y_0+v_yt\) and \(z=z_0+v_zt\). Internal units are mm, ns and eV.
- The vertical mirror is an ideal circular surface normal to \(x\). The square grid has two perpendicular families of cylindrical wires at the same axial position. The families use the same pitch, diameter, and transverse offset. The model extends the grid across the opening and out to the outer edge of the front rim. The solver checks both families for the first impact on a side or cap.
- The cylinder starts at the back of the front mesh. Its upstream face occupies the band from the opening radius \(R\) to the outer radius \(R+t\), where \(t\) is `cylinder_wall_mm`. Use `--cylinder-wall-mm` to set it on the command line. A downstream crossing in this band is an impact with outward normal \((-1,0,0)\).
- Each impact has the same independent 10% probability of elastic scattering by default. The default reflection is specular about the local surface normal. The optional diffuse cosine law changes the outgoing direction and also conserves impact kinetic energy. The complementary event is absorption. A collision cap reports any unresolved histories separately.
- Secondary trajectories are conditional on emission. The laser footprint is a uniform centered disk. For the grid, the code samples the surface that the laser reaches first at each projected position. This counts each crossing area once. For the mirror, the code samples sites on the illuminated face. Each secondary starts with the specified secondary energy. Its direction is isotropic within the allowed outward, initially left-going solid angle. This branch uses no photoemission yield, so its fraction is per emitted left-going electron.
- The mirror stops tracking at the first downstream crossing of the mirror plane outside the disk. At the back of the front mesh, a crossing inside the mouth ends the history as entry into the hollow. An eligible electron that clears the outer rim is stray. A primary is eligible if it first arrives within the mesh opening. Tracking ends at entry into the hollow or escape past the rim, so it covers the front rim and front wires.

## Interpreting the output

The main primary fraction uses arrivals inside the stop footprint as its denominator. It includes eligible mesh bypasses with zero wire impacts. JSON also gives the rate per launched particle, the rate conditional on an actual impact among eligible arrivals, and the number of strays with zero impacts. These distinguish geometrical bypass from surface scattering. The secondary fraction is per emitted left-going launch. To compare the two mechanisms in electrons per pulse, supply the number of eligible primaries and the number of initially left-going surface emissions per pulse.

If eligible trajectories reach the collision limit, the viewer shows the lowest and highest possible escape fractions for the sample. JSON stores these as `bounds`, with `fraction` and `ci95` set to null. Increase the collision limit and repeat the run. A missing denominator also gives null values, with no bounds.

The default launch energy is 10 eV for each population. The field is 10 V/mm, the source-to-stop distance is 20 mm, and the stop radius is 5 mm. The wire pitch is 0.141 mm, the wire diameter is 0.015 mm, and the laser spot radius is 0.5 mm. Replace these values with device parameters before interpreting the numerical results for the instrument. Wilson intervals quantify how finite sampling affects each reported fraction. A zero-event run still has a finite upper interval.

## Verification

~~~powershell
uv run python -m unittest discover -s tests -v
~~~

The tests cover first contact on both wire families, overlapping illumination at wire crossings, the front rim, energy conservation, scoring, and seed reproducibility. Independent checks compare the simulated mirror fraction with an integral and the square grid transmission with its open area.
