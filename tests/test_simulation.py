from math import asin, hypot, isclose, sqrt
from random import Random
import unittest

from cxvmi.simulation import (
    ABSORBED, HOLLOW, STRAY, UNRESOLVED, UPSTREAM,
    E_OVER_M, BeamStop, Config, State, dot, downstream_time, fraction, scatter,
    simulate, sphere, speed_squared,
)


class PhysicsTest(unittest.TestCase):
    def test_axial_motion_matches_work_energy(self):
        config = Config()
        state = State((0, 0, 0), (-config.speed, 0, 0))
        t = downstream_time(state, config.distance_mm, config.acceleration)
        final = state.advance(t, config.acceleration)
        self.assertAlmostEqual(final.position[0], config.distance_mm)
        energy = speed_squared(final.velocity) / (2 * E_OVER_M)
        self.assertAlmostEqual(energy, config.energy_ev + config.field_v_mm * config.distance_mm)
        self.assertGreater(t, config.speed / config.acceleration)

    def test_isotropic_sampling_and_elastic_energy(self):
        rng = Random(3)
        directions = [sphere(rng, 1) for _ in range(10_000)]
        for axis in range(3):
            self.assertAlmostEqual(sum(v[axis] for v in directions) / len(directions), 0, delta=.02)
            self.assertAlmostEqual(
                sum(v[axis] ** 2 for v in directions) / len(directions), 1 / 3, delta=.02
            )
        velocity = (1.2, 2.4, -0.7)
        normal = (-1., 0., 0.)
        self.assertEqual(scatter(velocity, normal, "specular", rng), (-1.2, 2.4, -0.7))
        for _ in range(40):
            returned = scatter(velocity, normal, "diffuse", rng)
            self.assertGreaterEqual(dot(returned, normal), 0)
            self.assertAlmostEqual(speed_squared(velocity), speed_squared(returned))

    def test_finite_wire_side_and_cap(self):
        config = Config(field_v_mm=0, wire_pitch_mm=.4, wire_diameter_mm=.2, cylinder_wall_mm=0)
        stop = BeamStop(config, "mesh")
        start = State((stop.axis - 1, 0, 0), (1, 0, 0))
        hit = stop.impact(start, 1.1)
        self.assertAlmostEqual(hit.time, .9, places=10)
        self.assertEqual(hit.normal, (-1, 0, 0))
        cap = stop.impact(State((stop.axis, 0, -6), (0, 0, 1)), 2)
        self.assertAlmostEqual(cap.time, 1)
        self.assertEqual(cap.normal, (0, 0, -1))
        self.assertIsNone(stop.impact(State((stop.axis - 1, .2, .2), (1, 0, 0)), 1.1))

    def test_square_grid_uses_earliest_exposed_wire_surface(self):
        stop = BeamStop(Config(field_v_mm=0, wire_pitch_mm=.4, wire_diameter_mm=.2,
                               cylinder_wall_mm=0), "mesh")
        start = State((stop.axis - 1, .08, .06), (1, 0, 0))
        hit = stop.impact(start, 1.1)
        self.assertAlmostEqual(hit.time, .92, places=10)
        for found, expected in zip(hit.normal, (-.8, 0, .6)):
            self.assertAlmostEqual(found, expected)

        cap = stop.impact(State((stop.axis, -6, 0), (0, 1, 0)), 2)
        self.assertEqual(cap.time, 1)
        self.assertEqual(cap.normal, (0, -1, 0))

        parallel = BeamStop(Config(field_v_mm=0, wire_pitch_mm=.4, wire_diameter_mm=.2,
                                   mesh_layout="parallel"), "mesh")
        gap = State((stop.axis - 1, .2, 0), (1, 0, 0))
        self.assertIsNotNone(stop.impact(gap, 1.1))
        self.assertIsNone(parallel.impact(gap, 1.1))

    def test_grid_secondary_sampling_counts_a_wire_crossing_once(self):
        stop = BeamStop(Config(wire_pitch_mm=.4, wire_diameter_mm=.1, spot_radius_mm=.12), "mesh")
        r, spot = stop.radius, stop.config.spot_radius_mm
        rng = Random(9)
        crossing = 0
        draws = 4_000
        families = set()
        for _ in range(draws):
            (x, y, z), normal = stop._mesh_source_surface(rng)
            nearest = min(abs(y), abs(z))
            self.assertLessEqual(nearest, r)
            self.assertAlmostEqual(x, stop.axis - sqrt(r * r - nearest * nearest))
            crossing += max(abs(y), abs(z)) < r
            families.add(normal[2] == 0)
        strip_area = 2 * (r * sqrt(spot * spot - r * r) + spot * spot * asin(r / spot))
        overlap = 4 * r * r
        self.assertAlmostEqual(crossing / draws, overlap / (2 * strip_area - overlap), delta=.025)
        self.assertEqual(families, {False, True})

    def test_square_grid_spans_the_front_rim(self):
        stop = BeamStop(Config(field_v_mm=0), "mesh")
        y = stop.config.wire_pitch_mm * 40
        start = State((stop.axis - 1, y, .04), (1, 0, 0))
        hit = stop.impact(start, 2)
        self.assertFalse(stop.inside_footprint(start.position))
        self.assertGreater(stop.downstream, start.advance(hit.time, 0).position[0])

    def test_accelerated_thin_wire_collision(self):
        config = Config()
        stop = BeamStop(config, "mesh")
        start = State((0, 0, 0), (config.speed, 0, 0))
        final_time = downstream_time(start, stop.downstream, config.acceleration)
        hit = stop.impact(start, final_time)
        self.assertAlmostEqual(start.advance(hit.time, config.acceleration).position[0], stop.upstream)
        self.assertLess(hit.time, final_time)

    def test_boundaries_and_mirror_return(self):
        config = Config(field_v_mm=1, distance_mm=3, scatter_probability=1, max_collisions=4)
        stop = BeamStop(config, "mirror")
        axial = stop.trace(State((0, 0, 0), (config.speed, 0, 0)), Random(0))
        self.assertEqual(axial.outcome, UNRESOLVED)
        self.assertEqual(axial.impacts, 4)
        oblique = stop.trace(
            State((0,0,0), (.9 * config.speed, sqrt(.19) * config.speed, 0)), Random(0)
        )
        self.assertEqual(oblique.outcome, STRAY)
        self.assertEqual(oblique.impacts, 1)
        self.assertGreater(hypot(*oblique.endpoint.position[1:]), config.radius_mm)
        self.assertAlmostEqual(oblique.endpoint.position[0], config.distance_mm)

    def test_mesh_gap_stops_at_hollow_entrance(self):
        config = Config(field_v_mm=0, wire_pitch_mm=.4, wire_diameter_mm=.2)
        stop = BeamStop(config, "mesh")
        history = stop.trace(State((1, .2, .2), (config.speed, 0, 0)), Random(0))
        self.assertEqual(history.outcome, HOLLOW)
        self.assertEqual(history.impacts, 0)
        self.assertAlmostEqual(history.endpoint.position[0], stop.downstream)

    def test_cylinder_rim_intercepts_eligible_escape(self):
        config = Config(field_v_mm=0, scatter_probability=0)
        stop = BeamStop(config, "mesh")
        start = State((stop.upstream - .005, 4.985, .03), (1, 2, 0))
        impact = stop.impact(start, .03)
        self.assertAlmostEqual(impact.time, .02)
        self.assertEqual(impact.normal, (-1, 0, 0))
        blocked = stop.trace(start, Random(0))
        self.assertTrue(blocked.eligible)
        self.assertEqual(blocked.outcome, ABSORBED)

        no_rim = BeamStop(Config(field_v_mm=0, cylinder_wall_mm=0), "mesh")
        escaped = no_rim.trace(start, Random(0))
        self.assertEqual(escaped.outcome, STRAY)
        self.assertEqual(escaped.impacts, 0)

    def test_cylinder_rim_can_rescatter(self):
        stop = BeamStop(Config(), "mesh")
        start = State((stop.downstream - .5, 3.62, sqrt(36 - 3.62 ** 2)), (1, 0, 0))
        # The first random draw is below 10%. The second is above it.
        history = stop.trace(start, Random(31), secondary=True, keep_path=True)
        self.assertEqual(history.outcome, ABSORBED)
        self.assertEqual(history.impacts, 2)
        self.assertLess(history.segments[1][0].velocity[0], 0)
        self.assertAlmostEqual(history.endpoint.position[0], stop.downstream)
        self.assertAlmostEqual(hypot(*history.endpoint.position[1:]), 6)

        beyond_rim = State((stop.downstream - .5, 4.8, 6.4), (1, 0, 0))
        clear = stop.trace(beyond_rim, Random(31), secondary=True)
        self.assertEqual(clear.outcome, STRAY)
        self.assertEqual(clear.impacts, 0)

    def test_fixed_energy_left_going_photoelectrons(self):
        config = Config(energy_ev=12, secondary_energy_ev=3)
        for geometry in ("mirror", "mesh"):
            stop = BeamStop(config, geometry)
            rng = Random(14)
            for _ in range(100):
                state = stop.surface_source(rng)
                self.assertLess(state.velocity[0], 0)
                self.assertAlmostEqual(
                    speed_squared(state.velocity) / (2 * E_OVER_M), config.secondary_energy_ev
                )
        no_illumination = BeamStop(Config(spot_radius_mm=.01, wire_offset_mm=.05), "mesh")
        self.assertIsNone(no_illumination.surface_source(Random(1)))

    def test_energies_change_only_their_own_population(self):
        reference = simulate(Config(), 100, 100, 42)["results"]
        different_primary = simulate(Config(energy_ev=2), 100, 100, 42)["results"]
        different_secondary = simulate(Config(secondary_energy_ev=2), 100, 100, 42)["results"]
        for geometry, stop in reference.items():
            self.assertEqual(stop["secondary"], different_primary[geometry]["secondary"])
            self.assertEqual(stop["primary"], different_secondary[geometry]["primary"])
            self.assertNotEqual(stop["primary"], different_primary[geometry]["primary"])
            self.assertNotEqual(stop["secondary"], different_secondary[geometry]["secondary"])

    def test_zero_field_and_zero_reflection(self):
        no_field = Config(field_v_mm=0)
        for geometry in ("mirror", "mesh"):
            stop = BeamStop(no_field, geometry)
            state = stop.surface_source(Random(1))
            result = stop.trace(state, Random(1), secondary=True)
            self.assertEqual(result.outcome, UPSTREAM)
        absorbing = Config(scatter_probability=0)
        stop = BeamStop(absorbing, "mirror")
        result = stop.trace(State((0,0,0),(absorbing.speed,0,0)), Random(0))
        self.assertEqual(result.outcome, ABSORBED)

    def test_reproducibility_and_conservation_of_histories(self):
        config = Config()
        first = simulate(config, 1000, 500, 123)
        self.assertEqual(first, simulate(config, 1000, 500, 123))
        for stop in first["results"].values():
            for key in ("primary", "secondary"):
                report = stop[key]
                self.assertEqual(sum(report["outcomes"].values()), report["launched"])
                self.assertLessEqual(report["outcomes"]["stray"], report["eligible"])
                impacted = report["escape_per_impacted_eligible"]["numerator"]
                self.assertEqual(impacted + report["stray_without_impact"], report["outcomes"]["stray"])
        self.assertIsNone(fraction(0, 0)["fraction"])
        self.assertTrue(isclose(fraction(0, 500)["ci95"][0], 0, abs_tol=1e-12))
        self.assertGreater(fraction(0, 500)["ci95"][1], 0)
