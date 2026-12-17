import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cxvmi.__main__ import run_settings, simulation_arguments
from cxvmi.simulation import Config, DEFAULT_RUN


class SimulationInputsTest(unittest.TestCase):
    def settings(self, *arguments: str) -> tuple[Config, dict]:
        parser = argparse.ArgumentParser()
        simulation_arguments(parser)
        return run_settings(parser.parse_args(arguments))

    def test_existing_flags_and_defaults(self):
        config, run = self.settings("--geometry", "mesh", "--energy-ev", "7")
        self.assertEqual(config, Config(energy_ev=7))
        self.assertEqual(config.secondary_energy_ev, 10)
        self.assertEqual(run, {"geometry": "mesh", **DEFAULT_RUN})

    def test_file_values_and_explicit_overrides(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "custom setup.json"
            path.write_text(
                json.dumps({
                    "geometry": "mesh",
                    "primaries": 150,
                    "seed": 6,
                    "config": {"energy_ev": 14, "secondary_energy_ev": 2, "radius_mm": 3.5},
                }),
                encoding="utf-8-sig",
            )
            config, run = self.settings("--config", str(path), "--secondary-energy-ev", "3", "--seed", "42")
        self.assertEqual(config, Config(energy_ev=14, secondary_energy_ev=3, radius_mm=3.5))
        self.assertEqual(run, {"geometry": "mesh", "primaries": 150, "secondaries": 5000, "seed": 42})

    def test_invalid_key_and_number_type(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "inputs.json"
            path.write_text('{"config": {"wire_v_mm": 3}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unknown model settings: wire_v_mm"):
                self.settings("--config", str(path))
            path.write_text('{"config": {"energy_ev": true}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "config.energy_ev must be a number"):
                self.settings("--config", str(path))

    def test_secondary_energy_must_be_finite_and_positive(self):
        for value in ("0", "-1", "nan", "inf"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "secondary_energy_ev"):
                self.settings("--secondary-energy-ev", value)

    def test_cylinder_wall_accepts_zero_and_rejects_negative_thickness(self):
        config, _ = self.settings("--cylinder-wall-mm", "0")
        self.assertEqual(config.cylinder_wall_mm, 0)
        with self.assertRaisesRegex(ValueError, "cylinder_wall_mm"):
            self.settings("--cylinder-wall-mm", "-1")
