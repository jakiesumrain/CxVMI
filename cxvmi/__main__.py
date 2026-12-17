"""Run the simulations in a terminal or start the local viewer."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from .simulation import DEFAULT_RUN, Config, simulate


def simulation_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", type=Path, help="Read run settings from a JSON file")
    parser.add_argument(
        "--geometry", choices=("both", "mirror", "mesh"), default=argparse.SUPPRESS
    )
    for name in DEFAULT_RUN:
        parser.add_argument(f"--{name}", type=int, default=argparse.SUPPRESS)
    descriptions = {
        "energy_ev": "Fixed primary launch kinetic energy in eV",
        "secondary_energy_ev": "Fixed secondary launch kinetic energy in eV",
        "field_v_mm": "Field magnitude in V/mm, directed toward the source",
        "distance_mm": "Interaction point to the mirror face or wire axes",
        "radius_mm": "Mirror radius and hollow-mouth radius",
        "cylinder_wall_mm": "Radial thickness of the cylinder rim in mm (mesh only)",
        "wire_pitch_mm": "Center-to-center wire spacing",
        "wire_diameter_mm": "Wire diameter",
        "wire_offset_mm": "Transverse shift applied to each wire family",
        "mesh_layout": "Square grid or legacy parallel wires",
        "spot_radius_mm": "Radius of the uniform laser footprint used for emission sites",
        "scatter_probability": "Probability of elastic scattering per impact",
        "scatter_law": "Specular reflection or diffuse cosine-weighted reflection",
        "max_collisions": "Classify a trajectory still scattering after this many impacts as unresolved",
    }
    for name, default in asdict(Config()).items():
        parser.add_argument(
            "--" + name.replace("_", "-"),
            type=type(default),
            default=argparse.SUPPRESS,
            help=descriptions[name],
        )


def run_settings(args: argparse.Namespace) -> tuple[Config, dict]:
    run = {"geometry": "both", **DEFAULT_RUN}
    defaults = asdict(Config())
    model = defaults.copy()
    overrides = vars(args)
    if args.config is not None:
        try:
            document = json.loads(args.config.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise ValueError(f"Cannot read input file {args.config}: {exc}") from exc
        if not isinstance(document, dict):
            raise ValueError("The input file must contain a JSON object.")
        extra = document.keys() - run.keys() - {"config"}
        if extra:
            raise ValueError(f"Unknown run settings: {', '.join(sorted(extra))}.")
        values = document.get("config", {})
        if not isinstance(values, dict):
            raise ValueError("The 'config' field must contain a JSON object.")
        extra = values.keys() - model.keys()
        if extra:
            raise ValueError(f"Unknown model settings: {', '.join(sorted(extra))}.")
        run.update({name: document[name] for name in run if name in document})
        model.update(values)

    run.update({name: overrides[name] for name in run if name in overrides})
    if run["geometry"] not in ("both", "mirror", "mesh"):
        raise ValueError("geometry must be both, mirror, or mesh.")
    for name, default in defaults.items():
        value = overrides.get(name, model[name])
        allowed = (int, float) if type(default) is float else (type(default),)
        if type(value) not in allowed:
            expected = {float: "a number", int: "an integer", str: "a string"}[type(default)]
            raise ValueError(f"config.{name} must be {expected}.")
        model[name] = value
    return Config(**model), run


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    simulation = commands.add_parser("simulate", help="Run a seeded batch and print a summary")
    simulation_arguments(simulation)
    simulation.add_argument("--output", type=Path, help="Save all results and sample trajectories as JSON")
    server = commands.add_parser("serve", help="Run the interactive viewer on 127.0.0.1")
    server.add_argument("--port", type=int, default=8765)
    server.add_argument("--no-browser", action="store_true", help="Skip opening the default browser")
    snapshot = commands.add_parser("snapshot", help="Make a standalone HTML viewer for a saved run")
    snapshot.add_argument("result", type=Path)
    snapshot.add_argument("html", type=Path)
    snapshot.add_argument(
        "--pyodide-dir", type=Path, help="Embed Pyodide 0.29.0 and its license for offline runs"
    )
    args = parser.parse_args()
    if args.command == "serve":
        from .web import serve
        serve(args.port, open_browser=not args.no_browser)
        return
    if args.command == "snapshot":
        from .web import write_snapshot
        try:
            write_snapshot(args.result, args.html, args.pyodide_dir)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(f"Saved {args.html}")
        return

    try:
        config, settings = run_settings(args)
        result = simulate(config, **settings)
    except (ValueError, TypeError, OverflowError) as exc:
        parser.error(str(exc))
    for geometry, data in result["results"].items():
        for source in ("primary", "secondary"):
            population = data[source]
            stat = population["escape_per_eligible"]
            value = stat["fraction"]
            ci95 = stat["ci95"]
            if stat["unresolved"]:
                lower, upper = stat["bounds"]
                print(
                    f"{geometry:6} {source:9} {stat['numerator']:,}/{stat['denominator']:,} "
                    f"escaped so far, {stat['unresolved']:,} eligible unresolved at the collision limit "
                    f"(sample bounds {lower:.4%} to {upper:.4%})"
                )
                continue
            if value is None:
                print(f"{geometry:6} {source:9} no eligible histories")
                continue
            print(
                f"{geometry:6} {source:9} {stat['numerator']:,}/{stat['denominator']:,} "
                f"escaped ({value:.4%}; 95% Wilson interval {ci95[0]:.4%} to {ci95[1]:.4%})"
            )
            if population["outcomes"]["collision_limit"]:
                print(f"  {population['outcomes']['collision_limit']:,} unresolved at the collision limit")
    if args.output:
        args.output.write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
        print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
