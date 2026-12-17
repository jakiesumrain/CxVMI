"""Checks with known answers independent of the event and scoring solvers."""

from math import ceil, hypot, sqrt
from random import Random
import unittest

from cxvmi.simulation import (
    E_OVER_M, UNRESOLVED, BeamStop, Config, State, fraction, simulate, speed_squared,
)


def mirror_quadrature(config, samples):
    """Integrate p**j over isotropic primary launch cosines with a mirror hit."""
    a, speed = config.acceleration, config.speed
    probability = 0.0
    eligible = 0
    for i in range(samples):
        mu = (2 * i + 1) / samples - 1
        vx = speed * mu
        vt = speed * sqrt(1 - mu**2)
        w = sqrt(vx**2 + 2 * a * config.distance_mm)
        rho = vt * (w - vx) / a
        if rho < config.radius_mm:
            eligible += 1
            step = vt * 2 * w / a
            hits = ceil((config.radius_mm - rho) / step)
            probability += config.scatter_probability**hits
    return probability / eligible


class ValidationTest(unittest.TestCase):
    def test_mirror_primary_probability(self):
        expected = mirror_quadrature(Config(), 200_000)
        self.assertAlmostEqual(expected, .091223, delta=.000001)
        pop = simulate(Config(), 25_000, 0, 42, "mirror")["results"]["mirror"]["primary"]
        stat = pop["escape_per_eligible"]
        sigma = sqrt(expected * (1 - expected) / stat["denominator"])
        self.assertLess(abs(stat["fraction"] - expected), 5 * sigma)

    def test_normal_incidence_square_grid_transmission(self):
        # A central unit cell has open fraction (1 - diameter/pitch)**2.
        c = Config(wire_pitch_mm=.4, wire_diameter_mm=.1, field_v_mm=0)
        stop = BeamStop(c, "mesh")
        n = 40
        coords = [c.wire_pitch_mm * ((i + .5) / n - .5) for i in range(n)]
        transmitted = 0
        for y in coords:
            for z in coords:
                state = State((stop.axis - 1, y, z), (1, 0, 0))
                hit = stop.impact(state, 1 + stop.radius)
                if hit is None:
                    transmitted += 1
                else:
                    offset = min(abs(y), abs(z))
                    expected = 1 - sqrt(stop.radius**2 - offset**2)
                    self.assertAlmostEqual(hit.time, expected, places=12)
        self.assertEqual(transmitted / n**2, (1 - c.wire_diameter_mm / c.wire_pitch_mm)**2)

    def test_oblique_accelerated_contact_both_families(self):
        c = Config()
        stop = BeamStop(c, "mesh")
        # Construct the launch backwards from a known impact on the front arc.
        t = .25
        for swap in (False, True):
            x = stop.axis - .8 * stop.radius
            y, z = .6 * stop.radius, .05
            vy, vz = -.025, .03
            normal = (-.8, .6, 0)
            if swap:
                y, z, vy, vz = z, y, vz, vy
                normal = (-.8, 0, .6)
            start = State((x - t - .5 * c.acceleration * t**2, y - vy*t, z - vz*t),
                          (1, vy, vz))
            hit = stop.impact(start, .3)
            self.assertAlmostEqual(hit.time, t, places=12)
            for actual, expected in zip(hit.normal, normal):
                self.assertAlmostEqual(actual, expected, places=10)

    def test_grazing_and_tangent(self):
        stop = BeamStop(Config(field_v_mm=0), "mesh")
        for offset, hits in ((-1e-9, True), (0, False), (1e-9, False)):
            y = stop.radius + offset
            hit = stop.impact(State((stop.axis - 1, y, .05), (1, 0, 0)), 1.1)
            self.assertEqual(hit is not None, hits)
            if hits:
                self.assertAlmostEqual(hypot(hit.time - 1, y), stop.radius, places=12)

    def test_no_artificial_field_work_on_repeated_bounces(self):
        c = Config(field_v_mm=100, secondary_energy_ev=.0001, scatter_probability=1)
        for geometry in ("mirror", "mesh"):
            stop = BeamStop(c, geometry)
            start = State((stop.upstream, 0, .05), (-c.secondary_speed, 0, 0))
            history = stop.trace(start, Random(42), secondary=True, keep_path=True)
            self.assertEqual(history.outcome, UNRESOLVED)
            self.assertEqual(len(history.segments), c.max_collisions)
            self.assertEqual(history.impacts, c.max_collisions)
            energy = speed_squared(history.endpoint.velocity) / (2 * E_OVER_M)
            self.assertAlmostEqual(energy, c.secondary_energy_ev, delta=1e-10)

    def test_collision_limit_bounds_exclude_ineligible_histories(self):
        result = simulate(Config(scatter_probability=1, max_collisions=1), 500, 100, 42)
        for stop in result["results"].values():
            pop = stop["primary"]
            eligible = pop["escape_per_eligible"]
            self.assertIsNone(eligible["ci95"])
            self.assertIsNone(eligible["fraction"])
            self.assertEqual(eligible["unresolved"], pop["impacted_eligible"])
            self.assertEqual(pop["escape_per_impacted_eligible"]["bounds"], [0, 1])
            self.assertEqual(pop["escape_per_launch"]["bounds"], [0, pop["impacted_eligible"]/500])
        mesh = result["results"]["mesh"]["primary"]
        self.assertGreater(mesh["outcomes"][UNRESOLVED], mesh["impacted_eligible"])
        self.assertEqual(fraction(3, 10, 2)["bounds"], [.3, .5])
        self.assertEqual(fraction(0, 50_000)["ci95"][0], 0)
        self.assertEqual(fraction(50_000, 50_000)["ci95"][1], 1)
