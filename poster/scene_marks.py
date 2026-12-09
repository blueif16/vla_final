"""Where things sit in two of the poster's pictures, measured in the simulator, so the rings drawn on them come from
the scene's geometry and not from anyone's eye.

    goal   LIBERO-Goal task 0, starting state 0: the table picture the model receives after openpi's 10 wait steps, and
           for every object and fixture the box around all of its geom points as projected into that picture.
    plate  LIBERO-Spatial task 7, starting state 0, plate moved 35 cm (stage1/perturb.py spec plate_d3): the same
           picture, and the plate's old spot (radius check() uses) and new spot as circles in it.

Same steps as stage1/scene_check.py (seed 7, reset, set_init_state, the change, 10 wait steps; the picture turned 180
degrees and resized to 224 px as openpi's client does) and the same projection (scene_check._project_circle). Writes
poster/assets/scene-marks/{goal_t0_s0_table.png, plate_t7_s0_d3_table.png, marks.json}.

Runs in the LIBERO client venv (Python 3.8), on the CPU, in well under a minute:
    cd ~/vla_final && source ~/openpi/examples/libero/.venv/bin/activate
    export PYTHONPATH=$PYTHONPATH:$HOME/openpi/third_party/libero MUJOCO_GL=glx \
           LIBERO_CONFIG_PATH=$HOME/openpi/examples/libero/.libero_config
    python poster/scene_marks.py
"""

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stage1"))
import perturb  # noqa: E402
import scene_check as sc  # noqa: E402

OUT = ROOT / "poster" / "assets" / "scene-marks"
RES = 256


def project(sim, pts, res=RES, size=224):
    """(col, row) in the model's 224-px table picture of world points; the math of scene_check._project_circle."""
    m, d = sim.model, sim.data
    cid = m.camera_name2id("agentview")
    pc = (pts - d.cam_xpos[cid]) @ d.cam_xmat[cid].reshape(3, 3)
    f = 0.5 * res / np.tan(np.radians(m.cam_fovy[cid]) / 2)
    col = (res - 1) / 2 + f * pc[:, 0] / -pc[:, 2]
    row = (res - 1) / 2 - f * pc[:, 1] / -pc[:, 2]
    col = (res - 1) - col  # flipped vertically by robosuite, then turned 180 degrees by openpi
    s = size / res
    return np.stack([col * s, row * s], 1)


def scene(suite_name, task_id, spec=None):
    from libero.libero import benchmark
    from libero.libero.envs import OffScreenRenderEnv

    suite = benchmark.get_benchmark_dict()[suite_name]()
    task = suite.get_task(task_id)
    env = OffScreenRenderEnv(bddl_file_name=sc._bddl(task), camera_heights=RES, camera_widths=RES)
    env.seed(sc.SEED)
    env.reset()
    env.set_init_state(suite.get_task_init_states(task_id)[0])
    info = perturb.apply(env, perturb.load_spec(spec)) if spec else None
    for _ in range(sc.WAIT):
        obs, _, _, _ = env.step(sc.DUMMY)
    return env, task, info, sc._model_view(obs["agentview_image"])


def main():
    from PIL import Image

    OUT.mkdir(parents=True, exist_ok=True)
    marks = {}

    env, task, _, img = scene("libero_goal", 0)
    Image.fromarray(img).save(OUT / "goal_t0_s0_table.png")
    sim = env.env.sim
    m, d = sim.model, sim.data
    geom_root = m.body_rootid[m.geom_bodyid]
    objects = {}
    for name, o in {**env.env.objects_dict, **env.env.fixtures_dict}.items():
        rb = m.body_name2id(o.root_body)
        pts = np.concatenate([perturb._geom_points(m, d, g) for g in np.where(geom_root == rb)[0]])
        px = project(sim, pts)
        objects[name] = {"box": [round(float(v), 1) for v in (*px.min(0), *px.max(0))],
                         "centre": [round(float(v), 1) for v in project(sim, d.xpos[rb][None])[0]]}
    marks["goal"] = {"suite": "libero_goal", "task": 0, "state": 0, "language": task.language,
                     "image": "goal_t0_s0_table.png", "objects": objects}
    env.close()

    env, task, info, img = scene("libero_spatial", 7, "plate_d3")
    Image.fromarray(img).save(OUT / "plate_t7_s0_d3_table.png")
    sim = env.env.sim
    z = perturb.footprints(env)["plate_1"]["z"][1]
    rings = {}
    for key, xy in (("old", info["old_xy"]), ("new", info["new_xy"])):
        rc = sc._project_circle(sim, xy, info["old_spot_radius_m"], z, RES)  # (row, col)
        rings[key] = [[round(float(c), 1), round(float(r), 1)] for r, c in rc]
    marks["plate"] = {"suite": "libero_spatial", "task": 7, "state": 0, "spec": "plate_d3", "language": task.language,
                      "image": "plate_t7_s0_d3_table.png", "radius_m": info["old_spot_radius_m"], "rings": rings}
    env.close()

    (OUT / "marks.json").write_text(json.dumps(marks, indent=1))
    print(json.dumps({k: (v if k != "plate" else {**v, "rings": "…"}) for k, v in marks.items()}, indent=1))


if __name__ == "__main__":
    main()
