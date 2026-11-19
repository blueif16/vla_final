"""Scene changes for stage 1: move one object (experiment 5) or the table camera (experiment 4) at the start of an
episode, and watch what the robot does with the moved object.

Owner: scene-perturb (overnight run, 2026-11-18). The specs and the reasons behind every number are in
stage1/conditions/scene_plate.yaml and stage1/conditions/scene_camera.yaml. stage1/scene_check.py verifies the specs
on every stored starting state and renders stills.

How stage1/run_libero.py --scene NAME uses this module (Python 3.8, LIBERO's OffScreenRenderEnv, robosuite 1.4.1,
mujoco 3.2.3):

    spec = load_spec(NAME)                  # once per run
    env.reset(); env.set_init_state(state)  # every episode; robosuite's hard reset rebuilds the model, so nothing
    info = apply(env, spec)                 # from the last episode survives. Call apply once, right after
                                            # set_init_state and BEFORE openpi's 10 wait steps.
    ... after every env.step:  check(env, spec)

apply() raises SceneError when the change can't be made as specified. For a moved object it runs five tests (overlap
no worse than LIBERO's own layouts, no contact except the table, on the table, within the arm's reach, wholly inside
the table camera's picture; scene_plate.yaml says why). Never catch that to run the episode anyway: the episode would
not be the condition its name says. Run a spec only on its task_ids(spec).
All returned values are plain Python (JSON-safe).

The observation returned by set_init_state is from before apply(); the wait steps that follow render fresh images, and
the runner only sends images from after them.
"""

import math
import pathlib

import numpy as np
import yaml

CONDITIONS = pathlib.Path(__file__).resolve().parent / "conditions"
SPEC_FILES = ("scene_plate.yaml", "scene_camera.yaml")
TABLE_GEOM = "table_collision"
VIEW_RES = 256  # px; openpi's LIBERO client renders 256 x 256 and resizes to 224 without cropping


class SceneError(RuntimeError):
    """The scene change can't be made the way the spec says."""


# ---------------------------------------------------------------------------------------------------------------------
# specs


def load_spec(name):
    """The spec called `name` from stage1/conditions/scene_*.yaml, with its file's defaults filled in."""
    found = []
    for fname in SPEC_FILES:
        path = CONDITIONS / fname
        if not path.exists():
            continue
        data = yaml.safe_load(path.read_text())
        if name in (data.get("specs") or {}):
            spec = dict(data.get("defaults") or {})
            spec.update(data["specs"][name])
            spec["name"] = name
            spec["spec_file"] = str(path.relative_to(CONDITIONS.parent.parent))
            found.append(spec)
    if not found:
        raise KeyError(f"no scene spec '{name}' in {', '.join(SPEC_FILES)} under {CONDITIONS}")
    if len(found) > 1:
        raise KeyError(f"scene spec '{name}' is defined in more than one file")
    spec = found[0]
    if spec.get("kind") not in ("move_object", "camera_orbit"):
        raise ValueError(f"scene spec '{name}': unknown kind {spec.get('kind')!r}")
    return spec


def task_ids(spec):
    """The task ids the spec may run on (None = every task in the suite)."""
    ids = spec.get("task_ids")
    return None if ids is None else [int(i) for i in ids]


# ---------------------------------------------------------------------------------------------------------------------
# apply / check


def apply(env, spec):
    """Make the scene change for this episode. Returns what was done."""
    sim = env.env.sim
    prev = getattr(env, "_scene_state", None)
    if prev is not None and prev.get("sim") is sim:
        raise SceneError("apply() was already called on this episode's scene; call env.reset() first")
    if spec["kind"] == "move_object":
        info, state = _move_object(env, spec)
    else:
        info, state = _orbit_camera(env, spec)
    state["sim"] = sim  # robosuite's hard reset builds a new MjSim, so this marks the episode
    env._scene_state = state
    return info


def check(env, spec):
    """Called after every step. For a moved object, where the watched object is relative to the old spot.

    Keys (move_object):
      bowl_at_old_plate_spot   the watched object (the bowl the goal puts on the plate) rests on the bare table inside
                               the circle the plate covered before it was moved: its centre is within the plate's
                               radius of the plate's old centre, it touches the table, and it touches neither the
                               gripper nor the plate
      bowl_over_old_plate_spot its centre is inside that circle at any height and it isn't touching the plate (e.g.
                               carried over it)
      plate_pushed             the plate's centre is more than plate_pushed_m from where apply() put it
      bowl_to_old_spot_m, bowl_to_plate_m, plate_shift_m   distances (xy, metres) at this step
    """
    if spec["kind"] != "move_object":
        return {}
    st = env._scene_state
    sim = env.env.sim
    d = sim.data
    bowl_xy = d.xpos[st["watch_root"]][:2]
    plate_xy = d.xpos[st["object_root"]][:2]
    to_old = float(np.linalg.norm(bowl_xy - st["old_xy"]))
    inside = to_old <= st["radius"]
    touch = _touching(sim, st["watch_root"])
    on_plate = st["object_root"] in touch["roots"]
    on_table = bool(touch["geoms"] & st["table_geoms"])
    rests = inside and on_table and not on_plate and not (touch["roots"] & st["robot_roots"])
    shift = float(np.linalg.norm(plate_xy - st["new_xy"]))
    return {
        "bowl_at_old_plate_spot": bool(rests),
        "bowl_over_old_plate_spot": bool(inside and not on_plate),
        "plate_pushed": bool(shift > float(spec.get("plate_pushed_m", 0.02))),
        "bowl_to_old_spot_m": round(to_old, 4),
        "bowl_to_plate_m": round(float(np.linalg.norm(bowl_xy - plate_xy)), 4),
        "plate_shift_m": round(shift, 4),
    }


# ---------------------------------------------------------------------------------------------------------------------
# experiment 5: move one object


def _move_object(env, spec):
    sim = env.env.sim
    m, d = sim.model, sim.data
    name = spec["object"]
    objects = env.env.objects_dict
    if name not in objects:
        raise SceneError(f"this scene has no object '{name}'")
    root = m.body_name2id(objects[name].root_body)
    jid = m.joint_name2id(objects[name].joints[0])
    if m.jnt_type[jid] != 0:  # mjJNT_FREE
        raise SceneError(f"'{name}' has no free joint")
    qa, va = int(m.jnt_qposadr[jid]), int(m.jnt_dofadr[jid])
    watch = _watched_object(env, name, spec)
    watch_root = m.body_name2id(objects[watch].root_body)

    before = footprints(env)
    old_xy = d.xpos[root][:2].copy()
    radius = before[name]["radius"]
    theta = math.radians(float(spec["direction_deg"]))
    delta = float(spec["distance_m"]) * np.array([math.cos(theta), math.sin(theta)])

    d.qpos[qa:qa + 2] += delta
    d.qvel[va:va + 6] = 0.0
    sim.forward()
    new_xy = d.xpos[root][:2].copy()
    plate_top = before[name]["z"][1]
    after = footprints(env, below=plate_top + 0.005)

    # 1. overlap with every other object no worse than LIBERO's own layouts allow: seen from above (whole objects),
    #    and at the moved object's own height (only the parts of other objects below its top + 5 mm)
    limit = float(spec["max_footprint_overlap_m"])
    limit_low = float(spec.get("max_overlap_at_object_height_m", limit))
    clearances, low_clearances = {}, {}
    for k, fp in after.items():
        if k == name:
            continue
        clearances[k] = round(float(_point_poly_dist(new_xy, fp["hull_xy"]) - radius), 4)
        if fp.get("low_hull_xy") is not None:
            low_clearances[k] = round(float(_point_poly_dist(new_xy, fp["low_hull_xy"]) - radius), 4)
    worst_k = min(clearances, key=clearances.get)
    if clearances[worst_k] < -limit:
        raise SceneError(f"moved {name} overlaps {worst_k} by {-clearances[worst_k]:.3f} m seen from above "
                         f"(limit {limit} m)")
    worst_low = min(low_clearances, key=low_clearances.get) if low_clearances else None
    if worst_low is not None and low_clearances[worst_low] < -limit_low:
        raise SceneError(f"moved {name} overlaps {worst_low} by {-low_clearances[worst_low]:.3f} m at its own height "
                         f"(limit {limit_low} m)")
    # 2. no collision with anything but the table
    table_geom = m.geom_name2id(TABLE_GEOM)
    table_root = int(m.body_rootid[m.geom_bodyid[table_geom]])
    table_geoms = {int(g) for g in np.where(m.body_rootid[m.geom_bodyid] == table_root)[0]}
    touch = _touching(sim, root)
    if touch["geoms"] - table_geoms:
        others = sorted({m.body_id2name(int(m.body_rootid[m.geom_bodyid[g]])) for g in touch["geoms"] - table_geoms})
        raise SceneError(f"moved {name} touches {others}")
    # 3. on the table top
    tpos, tsize = d.geom_xpos[table_geom], m.geom_size[table_geom]
    hull = after[name]["hull_xy"]
    edge = float(min(tsize[0] - np.abs(hull[:, 0] - tpos[0]).max(), tsize[1] - np.abs(hull[:, 1] - tpos[1]).max()))
    if edge < float(spec.get("min_table_margin_m", 0.0)):
        raise SceneError(f"moved {name} is {edge:.3f} m from the table edge")
    # 4. within the arm's reach
    base_xy = d.xpos[m.body_name2id("robot0_base")][:2]
    reach = float(np.linalg.norm(new_xy - base_xy))
    if reach > float(spec["max_reach_m"]):
        raise SceneError(f"moved {name} is {reach:.3f} m from the robot base (limit {spec['max_reach_m']} m)")
    # 5. wholly inside the table camera's picture
    cam = spec.get("visible_in", "agentview")
    margin_px = _margin_in_view(sim, cam, new_xy, radius, after[name]["z"], VIEW_RES)
    if margin_px < float(spec.get("min_view_margin_px", 0)):
        raise SceneError(f"moved {name} is not wholly in the {cam} image (margin {margin_px:.1f} px)")

    robot_root = m.body_rootid[m.body_name2id("robot0_base")]
    state = {
        "object_root": int(root), "watch_root": int(watch_root), "table_geoms": table_geoms,
        "robot_roots": {int(robot_root)}, "old_xy": old_xy, "new_xy": new_xy, "radius": float(radius),
    }
    info = {
        "kind": "move_object",
        "object": name,
        "watch": watch,
        "direction_deg": float(spec["direction_deg"]),
        "distance_m": float(spec["distance_m"]),
        "old_xy": [round(float(v), 4) for v in old_xy],
        "new_xy": [round(float(v), 4) for v in new_xy],
        "old_spot_radius_m": round(float(radius), 4),
        "min_clearance_m": clearances[worst_k],
        "min_clearance_object": worst_k,
        "min_clearance_at_object_height_m": low_clearances.get(worst_low),
        "min_clearance_at_object_height_object": worst_low,
        "table_margin_m": round(edge, 4),
        "reach_m": round(reach, 4),
        "view_margin_px": round(margin_px, 1),
        "watch_start_to_old_spot_m": round(float(np.linalg.norm(d.xpos[watch_root][:2] - old_xy)), 4),
    }
    return info, state


def _watched_object(env, name, spec):
    """The object the task's goal puts on `name` (e.g. akita_black_bowl_1 for every LIBERO-Spatial task)."""
    if spec.get("watch"):
        return spec["watch"]
    for pred in env.env.parsed_problem["goal_state"]:
        if len(pred) == 3 and pred[0].lower() == "on" and pred[2] == name:
            return pred[1]
    raise SceneError(f"the goal puts nothing on '{name}', so there is nothing to watch")


# ---------------------------------------------------------------------------------------------------------------------
# experiment 4: orbit the table camera


def _orbit_camera(env, spec):
    sim = env.env.sim
    m, d = sim.model, sim.data
    cid = m.camera_name2id(spec["camera"])
    if m.cam_bodyid[cid] != 0:
        raise SceneError(f"camera '{spec['camera']}' is attached to a body, not fixed in the world")
    table = m.geom_name2id(TABLE_GEOM)
    pivot = d.geom_xpos[table][:2].copy()  # the vertical line through the table's centre
    pos0, quat0 = m.cam_pos[cid].copy(), m.cam_quat[cid].copy()  # MuJoCo quaternions are (w, x, y, z)
    a = math.radians(float(spec["azimuth_deg"]))
    c, s = math.cos(a), math.sin(a)
    rel = pos0[:2] - pivot
    pos = np.array([pivot[0] + c * rel[0] - s * rel[1], pivot[1] + s * rel[0] + c * rel[1], pos0[2]])
    qz = np.array([math.cos(a / 2), 0.0, 0.0, math.sin(a / 2)])
    quat = _quat_mul(qz, quat0)
    m.cam_pos[cid] = pos
    m.cam_quat[cid] = quat
    sim.forward()  # data.cam_xpos / cam_xmat, which the renderer reads, come from the model here
    info = {
        "kind": "camera_orbit",
        "camera": spec["camera"],
        "azimuth_deg": float(spec["azimuth_deg"]),
        "pivot_xy": [round(float(v), 4) for v in pivot],
        "pos_before": [round(float(v), 4) for v in pos0],
        "pos_after": [round(float(v), 4) for v in d.cam_xpos[cid]],
        "quat_before": [round(float(v), 4) for v in quat0],
        "quat_after": [round(float(v), 4) for v in m.cam_quat[cid]],
    }
    return info, {"camera_id": int(cid)}


def _quat_mul(q1, q2):
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array([
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    ])


# ---------------------------------------------------------------------------------------------------------------------
# geometry helpers (also used by stage1/scene_check.py)


def footprints(env, below=None):
    """Top view of every object and fixture: convex hull (xy) of all its geoms' points, visual meshes included, its
    centre (the root body's position) and radius (largest distance from the centre to the hull). With `below` (a
    height), also "low_hull_xy": the hull of only the points under that height (None if fewer than three)."""
    from scipy.spatial import ConvexHull

    sim = env.env.sim
    m, d = sim.model, sim.data
    out = {}
    roots = {k: m.body_name2id(o.root_body) for k, o in {**env.env.objects_dict, **env.env.fixtures_dict}.items()}
    geom_root = m.body_rootid[m.geom_bodyid]
    for k, rb in roots.items():
        pts = np.concatenate([_geom_points(m, d, g) for g in np.where(geom_root == rb)[0]])
        hull = pts[ConvexHull(pts[:, :2]).vertices][:, :2]
        centre = d.xpos[rb][:2].copy()
        out[k] = {"centre": centre, "hull_xy": hull, "radius": float(np.linalg.norm(hull - centre, axis=1).max()),
                  "z": (float(pts[:, 2].min()), float(pts[:, 2].max()))}
        if below is not None:
            low = pts[pts[:, 2] <= below]
            try:
                out[k]["low_hull_xy"] = low[ConvexHull(low[:, :2]).vertices][:, :2] if len(low) >= 3 else None
            except Exception:  # all points on a line: no area, nothing to overlap
                out[k]["low_hull_xy"] = None
    return out


def _geom_points(m, d, g):
    t, s = m.geom_type[g], m.geom_size[g]
    if t == 7:  # mesh: vertices are stored in the geom's frame
        mid = m.geom_dataid[g]
        v = m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]]
    elif t == 6:  # box
        v = np.array([[a, b, c] for a in (-s[0], s[0]) for b in (-s[1], s[1]) for c in (-s[2], s[2])])
    elif t in (3, 5):  # capsule, cylinder
        ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        v = np.concatenate([np.stack([s[0] * np.cos(ang), s[0] * np.sin(ang), np.full(24, h)], 1) for h in (-s[1], s[1])])
    elif t == 2:  # sphere
        ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        v = np.stack([s[0] * np.cos(ang), s[0] * np.sin(ang), np.zeros(24)], 1)
    else:
        return np.zeros((0, 3))
    return d.geom_xpos[g] + v @ d.geom_xmat[g].reshape(3, 3).T


def _project(sim, cam, pts, res):
    """Pixel (col, row) of world points in the picture camera `cam` takes, row 0 at the top (pinhole model from
    MuJoCo's camera pose and fovy; MuJoCo cameras look along their -z axis with +y up). robosuite's observation is this
    picture flipped vertically, and openpi turns that by 180 degrees, so the model's picture is it flipped left-right;
    neither flip changes whether a point is inside the frame or how far from its edge."""
    m, d = sim.model, sim.data
    cid = m.camera_name2id(cam)
    pc = (pts - d.cam_xpos[cid]) @ d.cam_xmat[cid].reshape(3, 3)
    f = 0.5 * res / math.tan(math.radians(float(m.cam_fovy[cid])) / 2)
    col = (res - 1) / 2 + f * pc[:, 0] / -pc[:, 2]
    row = (res - 1) / 2 - f * pc[:, 1] / -pc[:, 2]
    return col, row


def _margin_in_view(sim, cam, centre_xy, radius, z_range, res):
    """Smallest distance (px) from the object's outline (a vertical cylinder of the given radius and heights) to the
    image border; negative when part of it is outside."""
    ang = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ring = np.stack([centre_xy[0] + radius * np.cos(ang), centre_xy[1] + radius * np.sin(ang)], 1)
    pts = np.concatenate([np.column_stack([ring, np.full(len(ang), z)]) for z in z_range])
    col, row = _project(sim, cam, pts, res)
    return float(min(col.min(), row.min(), (res - 1) - col.max(), (res - 1) - row.max()))


def _point_poly_dist(p, poly):
    """Distance from point p to a convex polygon (counter-clockwise, as scipy's 2-D hull returns it); negative inside."""
    n = len(poly)
    best, inside = np.inf, True
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ab = b - a
        t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0.0, 1.0)
        best = min(best, float(np.linalg.norm(p - (a + t * ab))))
        inside &= (ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) >= 0
    return -best if inside else best


def _touching(sim, root):
    """Geoms and root bodies in contact with any geom of the body tree `root`."""
    m, d = sim.model, sim.data
    geom_root = m.body_rootid[m.geom_bodyid]
    geoms, roots = set(), set()
    for i in range(d.ncon):
        c = d.contact[i]
        g1, g2 = int(c.geom1), int(c.geom2)
        if geom_root[g1] == root and geom_root[g2] != root:
            other = g2
        elif geom_root[g2] == root and geom_root[g1] != root:
            other = g1
        else:
            continue
        geoms.add(other)
        roots.add(int(geom_root[other]))
    return {"geoms": geoms, "roots": roots}
