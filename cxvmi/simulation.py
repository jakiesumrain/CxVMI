"""Nonrelativistic trajectories and surface events for the two beam stops."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from math import ceil, copysign, cos, floor, hypot, isfinite, pi, sin, sqrt
from random import Random

# 1 mm/ns = 10^6 m/s. 1 V/mm = 10^3 V/m.
E_OVER_M = 1.602176634e-19 / 9.1093837139e-31 * 1e-12
Vec = tuple[float, float, float]

ABSORBED = "absorbed"
STRAY = "stray"
HOLLOW = "entered_hollow"
OUTSIDE = "outside_footprint"
UPSTREAM = "no_downstream_crossing"
UNRESOLVED = "collision_limit"
OUTCOMES = (STRAY, HOLLOW, ABSORBED, OUTSIDE, UPSTREAM, UNRESOLVED)
DEFAULT_RUN = {"primaries": 25_000, "secondaries": 5_000, "seed": 42}


@dataclass(frozen=True, slots=True)
class Config:
    energy_ev: float = 10.0
    field_v_mm: float = 10.0
    distance_mm: float = 20.0
    radius_mm: float = 5.0
    wire_pitch_mm: float = 0.141
    wire_diameter_mm: float = 0.015
    wire_offset_mm: float = 0.0
    spot_radius_mm: float = 0.5
    scatter_probability: float = 0.10
    scatter_law: str = "specular"
    max_collisions: int = 200
    secondary_energy_ev: float = 10.0
    cylinder_wall_mm: float = 2.0
    mesh_layout: str = "square"

    def __post_init__(self) -> None:
        for name in (
            "energy_ev", "secondary_energy_ev", "distance_mm", "radius_mm", "wire_pitch_mm",
            "wire_diameter_mm", "spot_radius_mm",
        ):
            number = getattr(self, name)
            if isinstance(number, bool) or not isfinite(number) or number <= 0:
                raise ValueError(f"{name} must be finite and positive.")
        if isinstance(self.field_v_mm, bool) or not isfinite(self.field_v_mm) or self.field_v_mm < 0:
            raise ValueError("field_v_mm must be finite and nonnegative.")
        thickness = self.cylinder_wall_mm
        if isinstance(thickness, bool) or not isfinite(thickness) or thickness < 0:
            raise ValueError("cylinder_wall_mm must be finite and nonnegative.")
        if isinstance(self.wire_offset_mm, bool) or not isfinite(self.wire_offset_mm):
            raise ValueError("wire_offset_mm must be finite.")
        if isinstance(self.scatter_probability, bool) or not 0 <= self.scatter_probability <= 1:
            raise ValueError("scatter_probability must be between zero and one.")
        if self.wire_diameter_mm >= self.wire_pitch_mm:
            raise ValueError("Wire diameter must be smaller than wire pitch.")
        if self.distance_mm <= self.wire_radius:
            raise ValueError("The source must be upstream of the wire surfaces.")
        if self.spot_radius_mm > self.radius_mm:
            raise ValueError("The laser spot radius must fit inside the stop radius.")
        if self.scatter_law not in {"specular", "diffuse"}:
            raise ValueError("scatter_law must be specular or diffuse.")
        if self.mesh_layout not in {"square", "parallel"}:
            raise ValueError("mesh_layout must be square or parallel.")
        if type(self.max_collisions) is not int or self.max_collisions < 1:
            raise ValueError("max_collisions must be a positive integer.")

    @property
    def acceleration(self) -> float:
        # The field points left, so the electron accelerates right.
        return E_OVER_M * self.field_v_mm

    @property
    def speed(self) -> float:
        return sqrt(2 * E_OVER_M * self.energy_ev)

    @property
    def secondary_speed(self) -> float:
        return sqrt(2 * E_OVER_M * self.secondary_energy_ev)

    @property
    def wire_radius(self) -> float:
        return self.wire_diameter_mm / 2


@dataclass(frozen=True, slots=True)
class State:
    position: Vec
    velocity: Vec

    def advance(self, time: float, acceleration: float) -> State:
        x, y, z = self.position
        vx, vy, vz = self.velocity
        return State(
            (x + time * (vx + acceleration * time / 2), y + vy * time, z + vz * time),
            (vx + acceleration * time, vy, vz),
        )


@dataclass(frozen=True, slots=True)
class Wire:
    center: float
    half_length: float


@dataclass(frozen=True, slots=True)
class Impact:
    time: float
    normal: Vec


def dot(u: Vec, v: Vec) -> float:
    return u[0] * v[0] + u[1] * v[1] + u[2] * v[2]


def swap_transverse(vector: Vec) -> Vec:
    x, y, z = vector
    return x, z, y


def speed_squared(v: Vec) -> float:
    return dot(v, v)


def sphere(rng: Random, speed: float) -> Vec:
    # Uniform solid angle requires uniform cosine, not uniform polar angle.
    axial = rng.uniform(-1, 1)
    azimuth = rng.uniform(0, 2 * pi)
    transverse = sqrt(max(0.0, 1 - axial * axial)) * speed
    return axial * speed, transverse * cos(azimuth), transverse * sin(azimuth)


def scatter(v: Vec, normal: Vec, law: str, rng: Random) -> Vec:
    if law == "specular":
        twice_normal_speed = 2 * dot(v, normal)
        return tuple(component - twice_normal_speed * n for component, n in zip(v, normal))
    # Cosine-weighted reflection into the local outward hemisphere.
    tangent = (0.0, 0.0, 1.0) if abs(normal[2]) < 0.5 else (0.0, 1.0, 0.0)
    u = (
        tangent[1] * normal[2] - tangent[2] * normal[1],
        tangent[2] * normal[0] - tangent[0] * normal[2],
        tangent[0] * normal[1] - tangent[1] * normal[0],
    )
    length = sqrt(speed_squared(u))
    u = tuple(component / length for component in u)
    w = (
        normal[1] * u[2] - normal[2] * u[1],
        normal[2] * u[0] - normal[0] * u[2],
        normal[0] * u[1] - normal[1] * u[0],
    )
    theta = rng.uniform(0, 2 * pi)
    radial = sqrt(rng.random())
    axial = sqrt(1 - radial * radial)
    speed = sqrt(speed_squared(v))
    return tuple(
        speed * (axial * n + radial * (cos(theta) * a + sin(theta) * b))
        for n, a, b in zip(normal, u, w)
    )


def plane_times(state: State, plane: float, acceleration: float) -> tuple[float, ...]:
    x = state.position[0]
    vx = state.velocity[0]
    displacement = plane - x
    if acceleration == 0:
        return (displacement / vx,) if vx else ()
    discriminant = vx * vx + 2 * acceleration * displacement
    if discriminant < 0:
        return ()
    if discriminant == 0:
        return (-vx / acceleration,)
    # Stable quadratic roots, including a crossing near the current position.
    q = -(vx + copysign(sqrt(discriminant), vx)) / 2
    return (2 * q / acceleration, -displacement / q)


def downstream_time(state: State, plane: float, acceleration: float) -> float | None:
    for time in plane_times(state, plane, acceleration):
        if time >= 0 and state.velocity[0] + acceleration * time > 0:
            return time
    return None


def _value(coefficients: tuple[float, ...], x: float) -> float:
    result = 0.0
    for coefficient in reversed(coefficients):
        result = result * x + coefficient
    return result


def _bisect(coefficients: tuple[float, ...], left: float, right: float) -> float:
    positive = _value(coefficients, left) > 0
    for _ in range(42):
        mid = (left + right) / 2
        if (_value(coefficients, mid) > 0) == positive:
            left = mid
        else:
            right = mid
    return (left + right) / 2


def _roots_in_unit_interval(coefficients: tuple[float, ...]) -> list[float]:
    """Find sign-changing roots by splitting into monotone intervals."""
    while len(coefficients) > 1 and coefficients[-1] == 0:
        coefficients = coefficients[:-1]
    if len(coefficients) == 1:
        return []
    if len(coefficients) == 2:
        root = -coefficients[0] / coefficients[1]
        return [root] if 0 < root < 1 else []
    derivative = tuple(i * c for i, c in enumerate(coefficients) if i)
    cuts = [0.0, *_roots_in_unit_interval(derivative), 1.0]
    return [
        _bisect(coefficients, lo, hi)
        for lo, hi in zip(cuts, cuts[1:])
        if _value(coefficients, lo) * _value(coefficients, hi) < 0
    ]


class BeamStop:
    def __init__(self, config: Config, geometry: str) -> None:
        if geometry not in {"mirror", "mesh"}:
            raise ValueError("geometry must be mirror or mesh.")
        self.config = config
        self.geometry = geometry
        self.axis = config.distance_mm
        self.radius = config.wire_radius if geometry == "mesh" else 0.0
        self.upstream = self.axis - self.radius
        self.downstream = self.axis + self.radius
        self.square_grid = geometry == "mesh" and config.mesh_layout == "square"
        self.wire_span_radius = config.radius_mm + (config.cylinder_wall_mm if self.square_grid else 0)
        self.wires = self._make_wires() if geometry == "mesh" else []
        self.wire_centers = [wire.center for wire in self.wires]
        self.illumination = self._illuminated_strips()
        self.illumination_weights = [(hi - lo) * height for _, lo, hi, height in self.illumination]

    def _make_wires(self) -> list[Wire]:
        pitch = self.config.wire_pitch_mm
        offset = self.config.wire_offset_mm % pitch
        radius = self.wire_span_radius
        low = floor((-radius - offset) / pitch) + 1
        high = ceil((radius - offset) / pitch)
        return [
            Wire(y, sqrt((radius - y) * (radius + y)))
            for row in range(low, high)
            for y in [offset + row * pitch]
            if abs(y) < radius
        ]

    def _illuminated_strips(self) -> list[tuple[Wire, float, float, float]]:
        spot = self.config.spot_radius_mm
        strips = []
        for wire in self.wires:
            lo, hi = max(-spot, wire.center - self.radius), min(spot, wire.center + self.radius)
            if lo < hi:
                nearest = max(lo, min(hi, 0))
                height = min(wire.half_length, sqrt(max(0.0, (spot - nearest) * (spot + nearest))))
                if height > 0:
                    strips.append((wire, lo, hi, height))
        return strips

    def inside_footprint(self, position: Vec) -> bool:
        return hypot(position[1], position[2]) < self.config.radius_mm

    def _candidate_wires(self, low: float, high: float) -> list[Wire]:
        first = bisect_left(self.wire_centers, low - self.radius)
        end = bisect_right(self.wire_centers, high + self.radius)
        return self.wires[first:end]

    def _mesh_source_surface(self, rng: Random) -> tuple[Vec, Vec] | None:
        if not self.illumination:
            return None
        spot = self.config.spot_radius_mm
        while True:
            crossed = self.square_grid and rng.randrange(2) == 1
            wire, lo, hi, half_height = rng.choices(
                self.illumination, weights=self.illumination_weights
            )[0]
            y, z = rng.uniform(lo, hi), rng.uniform(-half_height, half_height)
            if y * y + z * z >= spot * spot:
                continue
            dy = y - wire.center
            if self.square_grid and any(
                abs(y) < other.half_length
                and (abs(z - other.center), not crossed) < (abs(dy), crossed)
                for other in self._candidate_wires(z, z)
            ):
                # The laser reaches the crosswire first. Reject this hidden surface.
                continue
            dx = -sqrt(max(0.0, (self.radius - dy) * (self.radius + dy)))
            position = (self.axis + dx, y, z)
            normal = (dx / self.radius, dy / self.radius, 0.0)
            if crossed:
                return swap_transverse(position), swap_transverse(normal)
            return position, normal

    def surface_source(self, rng: Random) -> State | None:
        """Sample a surface emission, conditional on laser hit and left-going launch."""
        spot = self.config.spot_radius_mm
        if self.geometry == "mirror":
            radius, angle = spot * sqrt(rng.random()), rng.uniform(0, 2 * pi)
            position = (self.axis, radius * cos(angle), radius * sin(angle))
            normal = (-1.0, 0.0, 0.0)
        else:
            surface = self._mesh_source_surface(rng)
            if surface is None:
                return None
            position, normal = surface

        speed = self.config.secondary_speed
        while True:
            velocity = sphere(rng, speed)
            if velocity[0] < 0 and dot(velocity, normal) > 0:
                return State(position, velocity)

    def _slab_intervals(self, state: State, horizon: float) -> list[tuple[float, float]]:
        a = self.config.acceleration
        internal = (
            t for plane in (self.upstream, self.downstream)
            for t in plane_times(state, plane, a)
            if 0 < t < horizon
        )
        cuts = sorted({0.0, horizon, *internal})
        return [
            (lo, hi) for lo, hi in zip(cuts, cuts[1:])
            if self.upstream <= state.advance((lo + hi) / 2, a).position[0] <= self.downstream
        ]

    def _wire_impact(self, state: State, wire: Wire, lo: float, hi: float) -> Impact | None:
        a, r = self.config.acceleration, self.radius
        # Bound lateral travel as well as axial travel. Otherwise, for a
        # grazing path a wire radius can be lost in the polynomial sum.
        y, vy = state.position[1] - wire.center, state.velocity[1]
        if vy:
            enter, leave = sorted(((-r - y) / vy, (r - y) / vy))
            lo, hi = max(lo, enter), min(hi, leave)
        elif abs(y) >= r:
            return None
        z, vz = state.position[2], state.velocity[2]
        if vz:
            z_times = sorted(((-wire.half_length - z) / vz, (wire.half_length - z) / vz))
            lo, hi = max(lo, z_times[0]), min(hi, z_times[1])
        elif abs(z) >= wire.half_length:
            return None
        if lo >= hi:
            return None

        duration = hi - lo
        start = state.advance(lo, a)
        x, y = start.position[0] - self.axis, start.position[1] - wire.center
        u, v = start.velocity[0] * duration, start.velocity[1] * duration
        w = a * duration * duration / 2
        # Squared distance to the wire axis minus r² is a quartic in normalized time.
        distance = (
            x * x + y * y - r * r,
            2 * (x * u + y * v),
            u * u + v * v + 2 * x * w,
            2 * u * w,
            w * w,
        )
        if distance[0] <= 0:
            # Only an incoming crossing of the cap can start a cap impact.
            if vz and lo == z_times[0]:
                cap_normal = (0.0, 0.0, -copysign(1.0, vz))
                return Impact(lo, cap_normal)
            if distance[1] < 0:
                length = hypot(x, y)
                return Impact(lo, (x / length, y / length, 0.0))

        derivative = tuple(i * c for i, c in enumerate(distance) if i)
        cuts = [0.0, *_roots_in_unit_interval(derivative), 1.0]
        for low, high in zip(cuts, cuts[1:]):
            if _value(distance, low) > 0 and _value(distance, high) < 0:
                time = lo + duration * _bisect(distance, low, high)
                position = state.advance(time, a).position
                nx, ny = position[0] - self.axis, position[1] - wire.center
                length = hypot(nx, ny)
                return Impact(time, (nx / length, ny / length, 0.0))
        return None

    def _family_impact(self, state: State, lo: float, hi: float) -> Impact | None:
        y, vy = state.position[1], state.velocity[1]
        first_y, last_y = sorted((y + lo * vy, y + hi * vy))
        closest = None
        for wire in self._candidate_wires(first_y, last_y):
            hit = self._wire_impact(state, wire, lo, hi if closest is None else closest.time)
            if hit is not None:
                closest = hit
        return closest

    def impact(self, state: State, horizon: float) -> Impact | None:
        if self.geometry == "mirror":
            if horizon <= 0:
                return None
            at_plane = state.advance(horizon, self.config.acceleration)
            if self.inside_footprint(at_plane.position) and at_plane.velocity[0] > 0:
                return Impact(horizon, (-1.0, 0.0, 0.0))
            return None
        cross_state = None
        if self.square_grid:
            cross_state = State(swap_transverse(state.position), swap_transverse(state.velocity))
        for lo, hi in self._slab_intervals(state, horizon):
            closest = self._family_impact(state, lo, hi)
            if cross_state is not None:
                cross_hit = self._family_impact(cross_state, lo, hi if closest is None else closest.time)
                if cross_hit is not None:
                    return Impact(cross_hit.time, swap_transverse(cross_hit.normal))
            if closest is not None:
                return closest
        return self._rim_impact(state, horizon)

    def _rim_impact(self, state: State, horizon: float) -> Impact | None:
        """Check the front face of the cylinder at the back of the mesh."""
        thickness = self.config.cylinder_wall_mm
        if not thickness:
            return None
        a = self.config.acceleration
        time = downstream_time(state, self.downstream, a)
        if time is None or time > horizon:
            return None
        _, y, z = state.advance(time, a).position
        inner = self.config.radius_mm
        if inner <= hypot(y, z) < inner + thickness:
            return Impact(time, (-1.0, 0.0, 0.0))
        return None

    def _no_crossing_horizon(self, state: State) -> float:
        # For a zero field, a particle may leave upstream or travel transversely.
        # Advance only far enough to exhaust possible wire collisions.
        x, y, z = state.position
        vx, vy, vz = state.velocity
        if vx < 0:
            return max(0.0, x / -vx)
        for position, velocity in ((y, vy), (z, vz)):
            if velocity:
                bound = copysign(self.wire_span_radius + self.radius, velocity)
                return max(0.0, (bound - position) / velocity)
        return 0.0

    def trace(
        self, state: State, rng: Random, *, secondary: bool = False, keep_path: bool = False
    ) -> History:
        a = self.config.acceleration
        arrival_time = downstream_time(state, self.upstream, a)
        eligible = secondary or (
            arrival_time is not None and self.inside_footprint(state.advance(arrival_time, a).position)
        )
        impacts = 0
        segments = []
        while True:
            already_clear = state.position[0] >= self.downstream and state.velocity[0] > 0
            time = 0.0 if already_clear else downstream_time(state, self.downstream, a)
            horizon = time if time is not None else self._no_crossing_horizon(state)
            hit = self.impact(state, horizon)
            duration = hit.time if hit is not None else horizon
            if keep_path and duration > 0:
                segments.append((state, duration))
            endpoint = state.advance(duration, a)
            if hit is None:
                if time is None:
                    outcome = UPSTREAM
                elif self.geometry == "mesh" and self.inside_footprint(endpoint.position):
                    outcome = HOLLOW
                elif eligible and (self.geometry == "mesh" or secondary or impacts):
                    outcome = STRAY
                else:
                    outcome = OUTSIDE
                return History(outcome, eligible, impacts, endpoint, segments)
            impacts += 1
            if rng.random() >= self.config.scatter_probability:
                return History(ABSORBED, eligible, impacts, endpoint, segments)
            if impacts >= self.config.max_collisions:
                return History(UNRESOLVED, eligible, impacts, endpoint, segments)
            velocity = scatter(endpoint.velocity, hit.normal, self.config.scatter_law, rng)
            # Restart at the contact. The outgoing direction excludes the
            # zero-time root. A spatial nudge would add field work per bounce.
            state = State(endpoint.position, velocity)


@dataclass(slots=True)
class History:
    outcome: str
    eligible: bool
    impacts: int
    endpoint: State
    segments: list[tuple[State, float]]

    def plot_points(self, acceleration: float) -> list[list[float]]:
        points = [self.segments[0][0].position] if self.segments else [self.endpoint.position]
        for start, duration in self.segments:
            times = {duration * i / 24 for i in range(1, 25)}
            if acceleration and 0 < (turn := -start.velocity[0] / acceleration) < duration:
                times.add(turn)
            points.extend(start.advance(time, acceleration).position for time in sorted(times))
        return [[round(component, 7) for component in point] for point in points]


def fraction(numerator: int, denominator: int, unresolved: int = 0) -> dict:
    """Bound censored outcomes without treating them as observed failures."""
    result = {
        "numerator": numerator, "denominator": denominator, "unresolved": unresolved,
        "fraction": None, "ci95": None,
    }
    if not denominator:
        return result
    observed = numerator / denominator
    if unresolved:
        result["bounds"] = [observed, (numerator + unresolved) / denominator]
        return result
    z = 1.95996398454
    center = (observed + z * z / (2 * denominator)) / (1 + z * z / denominator)
    half_width = z * sqrt(
        observed * (1 - observed) / denominator + z * z / (4 * denominator**2)
    ) / (1 + z * z / denominator)
    result["fraction"] = observed
    result["ci95"] = [
        max(0.0, center - half_width) if numerator else 0.0,
        min(1.0, center + half_width) if numerator < denominator else 1.0,
    ]
    return result


def run_population(stop: BeamStop, count: int, seed: int, *, secondary: bool) -> dict:
    def stream(offset: int) -> Random:
        # Integer seeds of opposite signs give identical streams. With seed
        # -231, the old secondary launch and collision seeds were -190 and 190.
        return Random(seed + offset if seed >= 0 else f"{seed}/{offset}")

    launch_rng = stream(41 if secondary else 0)
    collision_rng = stream(421 if secondary else 137)
    sample_rng = stream(901)
    outcomes = Counter({key: 0 for key in OUTCOMES})
    path_samples = defaultdict(list)
    eligible = impacted = stray_after_hit = unresolved = 0
    for _ in range(count):
        state = (
            stop.surface_source(launch_rng) if secondary
            else State((0.0, 0.0, 0.0), sphere(launch_rng, stop.config.speed))
        )
        if state is None:
            break
        # Reservoir sample each outcome so even a rare escape remains visible.
        result = stop.trace(state, collision_rng, secondary=secondary, keep_path=True)
        outcomes[result.outcome] += 1
        if result.eligible:
            eligible += 1
            unresolved += result.outcome == UNRESOLVED
            if result.impacts:
                impacted += 1
                stray_after_hit += result.outcome == STRAY
        samples = path_samples[result.outcome]
        index = sample_rng.randrange(outcomes[result.outcome])
        if index < 12:
            points = result.plot_points(stop.config.acceleration)
            if len(samples) < 12:
                samples.append(points)
            else:
                samples[index] = points

    launched = outcomes.total()
    return {
        "requested": count,
        "launched": launched,
        "outcomes": dict(outcomes),
        "eligible": eligible,
        "impacted_eligible": impacted,
        "stray_without_impact": outcomes[STRAY] - stray_after_hit,
        # Only eligible histories can eventually be scored as stray. All
        # collision-limited histories have at least one surface impact.
        "escape_per_launch": fraction(outcomes[STRAY], launched, unresolved),
        "escape_per_eligible": fraction(outcomes[STRAY], eligible, unresolved),
        "escape_per_impacted_eligible": fraction(stray_after_hit, impacted, unresolved),
        "paths": dict(path_samples),
    }


def simulate(config: Config, primaries: int, secondaries: int, seed: int, geometry: str = "both") -> dict:
    if any(type(n) is not int or n < 0 for n in (primaries, secondaries)):
        raise ValueError("Population sizes must be nonnegative integers.")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    geometries = ("mirror", "mesh") if geometry == "both" else (geometry,)
    results = {}
    for name in geometries:
        stop = BeamStop(config, name)
        results[name] = {
            "upstream_mm": stop.upstream,
            "scoring_plane_mm": stop.downstream,
            "wire_radius_mm": stop.radius,
            "wires": [[wire.center, wire.half_length] for wire in stop.wires],
            "primary": run_population(stop, primaries, seed, secondary=False),
            "secondary": run_population(stop, secondaries, seed, secondary=True),
        }
    return {"model_version": "0.2.0", "config": asdict(config), "seed": seed, "results": results}


def simulate_browser_request(payload: dict) -> dict:
    """Validate and run the same request from a web server or browser worker."""
    if not isinstance(payload, dict):
        raise ValueError("Expected a simulation request object.")
    config = Config(**payload["config"])
    primaries, secondaries = payload["primaries"], payload["secondaries"]
    for count in (primaries, secondaries):
        if type(count) is not int or not 0 <= count <= 250_000:
            raise ValueError("Use 0–250,000 histories per population in the browser.")
    return simulate(config, primaries, secondaries, payload["seed"], payload.get("geometry", "both"))
