"""Check the scene specs of stage1/perturb.py before any episode runs, headless, without the policy server.

    plate-verify   every stored starting state of every LIBERO-Spatial task, for each plate spec: apply() must accept
                   the move on the spec's tasks (and refuse it on the others), the plate must stay where it was put
                   through openpi's 10 wait steps, nothing else may move compared with the same start unmoved, and
                   check() must start false. Writes <out>/plate_verify.json.
    stills         renders what the model receives after the wait steps (table camera turned 180 degrees and resized to
                   224 px as openpi's client does, plus the wrist camera) for a few tasks, unchanged and under every
                   plate and camera spec; compares the camera specs' images with the unchanged ones; draws contact
                   sheets. Writes <out>/stills/*.png, <out>/sheet_*.png and <out>/stills.json.

Runs in the LIBERO client venv (Python 3.8):
    cd ~/vla_final && source ~/openpi/examples/libero/.venv/bin/activate
    export PYTHONPATH=$PYTHONPATH:$HOME/openpi/third_party/libero MUJOCO_GL=glx \
           LIBERO_CONFIG_PATH=$HOME/openpi/examples/libero/.libero_config
    python stage1/scene_check.py plate-verify
    python stage1/scene_check.py stills --tasks 0 7

Each scene is built once per task and seeded with 7, as openpi does, and every episode starts with env.reset().
"""

import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import perturb  # noqa: E402

DUMMY = [0.0] * 6 + [-1.0]
WAIT = 10
SEED = 7
PLATE_SPECS = ["plate_d1", "plate_d2", "plate_d3"]
CAM_SPECS = ["cam_s1", "cam_s2", "cam_s3", "cam_s4", "cam_s5"]


def _suite():
    from libero.libero import benchmark

    return benchmark.get_benchmark_dict()["libero_spatial"]()


def _bddl(task):
    from libero.libero import get_libero_path

    return str(pathlib.Path(get_libero_path("bddl_files")) / task.problem_folder / task.bddl_file)


# ---------------------------------------------------------------------------------------------------------------------
# plate-verify


def _verify_task(task_id):
    from libero.libero.envs.env_wrapper import ControlEnv

    suite = _suite()
    task = suite.get_task(task_id)
    states = suite.get_task_init_states(task_id)
    specs = {n: perturb.load_spec(n) for n in PLATE_SPECS}
    # physics only; rendering doesn't touch the simulation state
    env = ControlEnv(bddl_file_name=_bddl(task), has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
    env.seed(SEED)
    rows = []
    for trial in range(len(states)):
        for name, spec in specs.items():
            # every episode gets its own reset, so the fixtures (stove, cabinet) land where LIBERO's reset puts them,
            # which varies by about a centimetre from reset to reset
            env.reset()
            env.set_init_state(states[trial])
            sim = env.env.sim
            m, d = sim.model, sim.data
            row = {"task_id": task_id, "trial": trial, "spec": name,
                   "fixtures_xy": {k: [round(float(v), 4) for v in d.xpos[m.body_name2id(o.root_body)][:2]]
                                   for k, o in env.env.fixtures_dict.items()}}
            allowed = task_id in perturb.task_ids(spec)
            try:
                info = perturb.apply(env, spec)
            except perturb.SceneError as e:
                row.update(applied=False, allowed=allowed, reason=str(e), ok=not allowed)  # refused where allowed = fail
                rows.append(row)
                continue
            st = env._scene_state
            pj = m.joint_name2id(env.env.objects_dict[spec["object"]].joints[0])
            pa = int(m.jnt_qposadr[pj])
            q0 = d.qpos[pa:pa + 7].copy()
            roots = {k: m.body_name2id(o.root_body) for k, o in env.env.objects_dict.items() if k != spec["object"]}
            others0 = {k: d.xpos[r].copy() for k, r in roots.items()}
            only_table = True
            for _ in range(WAIT):
                env.step(DUMMY)
                touch = perturb._touching(sim, st["object_root"])
                only_table &= not (touch["geoms"] - st["table_geoms"])
            q1 = d.qpos[pa:pa + 7]
            rot = float(np.degrees(2 * np.arccos(min(1.0, abs(float(np.dot(q0[3:], q1[3:])))))))
            # LIBERO's stored starts hold every object a few centimetres above its support; openpi's wait steps let
            # them drop. So the test is that the plate ends up resting on the table top, not that z is unchanged.
            tg = m.geom_name2id(perturb.TABLE_GEOM)
            table_top = float(d.geom_xpos[tg][2] + m.geom_size[tg][2])
            plate_bottom = perturb.footprints(env)[spec["object"]]["z"][0]
            chk = perturb.check(env, spec)
            row.update(
                applied=True,
                allowed=allowed,
                info=info,
                plate_settle_m=round(float(np.linalg.norm(q1[:2] - q0[:2])), 5),
                plate_drop_m=round(float(q0[2] - q1[2]), 5),
                plate_bottom_above_table_m=round(plate_bottom - table_top, 5),
                plate_rot_deg=round(rot, 3),
                plate_touched_only_table=bool(only_table),
                others_moved_max_m=round(max(float(np.linalg.norm(d.xpos[r] - others0[k])) for k, r in roots.items()), 5),
                check_after_wait=chk,
            )
            row["ok"] = bool(
                not allowed  # a task the spec doesn't run on: nothing to check
                or row["plate_touched_only_table"]
                and row["plate_settle_m"] < 0.002
                and abs(row["plate_bottom_above_table_m"]) < 0.003
                and row["plate_rot_deg"] < 1.0
                and not chk["bowl_at_old_plate_spot"]
                and not chk["bowl_over_old_plate_spot"]
                and not chk["plate_pushed"]
            )
            rows.append(row)
    env.close()
    print(f"task {task_id}: {sum(r['ok'] for r in rows)}/{len(rows)} ok", flush=True)
    return rows


def plate_verify(out, procs):
    with mp.Pool(procs) as pool:
        per_task = pool.map(_verify_task, range(10))
    rows = [r for t in per_task for r in t]
    summary = {}
    for name in PLATE_SPECS:
        rs = [r for r in rows if r["spec"] == name]
        ap = [r for r in rs if r["applied"] and r["allowed"]]
        summary[name] = {
            "all_ok": all(r["ok"] for r in rs),
            "task_ids": perturb.task_ids(perturb.load_spec(name)),
            "applied_tasks": sorted({r["task_id"] for r in ap}),
            "outside_task_ids_accepted": sorted({r["task_id"] for r in rs if r["applied"] and not r["allowed"]}),
            "outside_task_ids_refused": sorted({r["task_id"] for r in rs if not r["applied"] and not r["allowed"]}),
            "applied_episodes": len(ap),
            "worst_clearance_m": min(r["info"]["min_clearance_m"] for r in ap),
            "worst_clearance_where": min(((r["info"]["min_clearance_m"], r["task_id"], r["trial"],
                                           r["info"]["min_clearance_object"]) for r in ap))[1:],
            "reach_m_range": [min(r["info"]["reach_m"] for r in ap), max(r["info"]["reach_m"] for r in ap)],
            "table_margin_min_m": min(r["info"]["table_margin_m"] for r in ap),
            "plate_settle_max_m": max(r["plate_settle_m"] for r in ap),
            "plate_drop_m_range": [min(r["plate_drop_m"] for r in ap), max(r["plate_drop_m"] for r in ap)],
            "plate_bottom_above_table_m_range": [min(r["plate_bottom_above_table_m"] for r in ap),
                                                 max(r["plate_bottom_above_table_m"] for r in ap)],
            "check_true_after_wait": sum(any(v for k, v in r["check_after_wait"].items() if isinstance(v, bool))
                                         for r in ap),
            "plate_rot_max_deg": max(r["plate_rot_deg"] for r in ap),
            "plate_touched_only_table_all": all(r["plate_touched_only_table"] for r in ap),
            "others_moved_during_wait_max_m": max(r["others_moved_max_m"] for r in ap),
            "view_margin_min_px": min(r["info"]["view_margin_px"] for r in ap),
            "refused_where_allowed": [(r["task_id"], r["trial"], r["reason"]) for r in rs if not r["applied"] and r["allowed"]],
            "watch_start_to_old_spot_min_m": min(r["info"]["watch_start_to_old_spot_m"] for r in ap),
            "old_spot_radius_m": sorted({r["info"]["old_spot_radius_m"] for r in ap}),
            "refusal_reasons_outside_task_ids": sorted({r["reason"].split(" by ")[0] for r in rs if not r["applied"]}),
        }
    out.mkdir(parents=True, exist_ok=True)
    (out / "plate_verify.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1))
    print(json.dumps(summary, indent=1))


# ---------------------------------------------------------------------------------------------------------------------
# stills


def _model_view(img, size=224):
    from openpi_client import image_tools

    # what stage1/run_libero.py sends: turned 180 degrees, resized with padding to 224, uint8
    return image_tools.convert_to_uint8(image_tools.resize_with_pad(np.ascontiguousarray(img[::-1, ::-1]), size, size))


def _project_circle(sim, centre_xy, radius, z, res, size=224):
    """Pixels (row, col) of a horizontal circle in the model's view of the table camera (pinhole model from MuJoCo's
    camera pose and fovy; MuJoCo cameras look along their -z axis with +y up)."""
    m, d = sim.model, sim.data
    cid = m.camera_name2id("agentview")
    ang = np.linspace(0, 2 * np.pi, 120)
    pts = np.stack([centre_xy[0] + radius * np.cos(ang), centre_xy[1] + radius * np.sin(ang), np.full(120, z)], 1)
    R = d.cam_xmat[cid].reshape(3, 3)
    pc = (pts - d.cam_xpos[cid]) @ R  # camera frame
    f = 0.5 * res / np.tan(np.radians(m.cam_fovy[cid]) / 2)
    col = (res - 1) / 2 + f * pc[:, 0] / -pc[:, 2]
    row = (res - 1) / 2 - f * pc[:, 1] / -pc[:, 2]  # row 0 at the top, as the camera sees it
    # robosuite's observation is that picture flipped vertically (OpenGL); openpi then turns it 180 degrees,
    # so the model's picture is the camera's picture flipped left-right
    col = (res - 1) - col
    s = size / res
    return np.stack([row * s, col * s], 1)


def stills(out, tasks):
    from libero.libero.envs import OffScreenRenderEnv
    from PIL import Image, ImageDraw

    suite = _suite()
    res = 256
    sdir = out / "stills"
    sdir.mkdir(parents=True, exist_ok=True)
    report = {}
    cells = {}
    for task_id in tasks:
        task = suite.get_task(task_id)
        states = suite.get_task_init_states(task_id)
        env = OffScreenRenderEnv(bddl_file_name=_bddl(task), camera_heights=res, camera_widths=res)
        env.seed(SEED)
        conds = ["unchanged"] + PLATE_SPECS + CAM_SPECS
        imgs = {}
        # 1. the runner's path: reset, set_init_state, apply, openpi's 10 wait steps, then the observation
        #    (the stove and cabinet land a little differently on every reset, as between real episodes)
        for cond in conds:
            env.reset()
            env.set_init_state(states[0])
            info = None
            if cond != "unchanged":
                spec = perturb.load_spec(cond)
                if task_id not in (perturb.task_ids(spec) or [task_id]):
                    continue
                info = perturb.apply(env, spec)
            for _ in range(WAIT):
                obs, _, _, _ = env.step(DUMMY)
            table, wrist = obs["agentview_image"].copy(), obs["robot0_eye_in_hand_image"].copy()
            imgs[cond] = (table, wrist)
            mv = _model_view(table)
            Image.fromarray(mv).save(sdir / f"t{task_id}_{cond}_table.png")
            Image.fromarray(_model_view(wrist)).save(sdir / f"t{task_id}_{cond}_wrist.png")
            cell = {"table": mv, "wrist": _model_view(wrist), "info": info}
            if cond.startswith("plate") or cond == "unchanged":
                # circles for the annotated sheet: red = the plate's old spot (check radius), green = where it is now
                fp = perturb.footprints(env)["plate_1"]
                sim = env.env.sim
                z = fp["z"][1]
                if info is not None:
                    cell["circles"] = [(_project_circle(sim, info["old_xy"], info["old_spot_radius_m"], z, res), "red"),
                                       (_project_circle(sim, info["new_xy"], info["old_spot_radius_m"], z, res), "lime")]
                else:
                    cell["circles"] = [(_project_circle(sim, fp["centre"], fp["radius"], z, res), "red")]
            cells[(task_id, cond)] = cell
        # 2. the camera alone: one scene after the wait steps, re-rendered with LIBERO's camera and then with each
        #    orbit, so nothing but the camera differs between the pictures compared
        env.reset()
        env.set_init_state(states[0])
        for _ in range(WAIT):
            obs, _, _, _ = env.step(DUMMY)
        sim = env.env.sim
        cid = sim.model.camera_name2id("agentview")
        pos0, quat0 = sim.model.cam_pos[cid].copy(), sim.model.cam_quat[cid].copy()
        # _orbit_camera ends with sim.forward(), which also brings the hand's kinematics (and so the wrist camera)
        # up to the state after the last step; do the same before the reference picture
        sim.forward()
        base = env.env._get_observations(force_update=True)
        base_t, base_w = base["agentview_image"].copy(), base["robot0_eye_in_hand_image"].copy()
        rep = {"same_scene_rendered_twice_max_abs_diff": int(np.abs(
            env.env._get_observations(force_update=True)["agentview_image"].astype(int) - base_t.astype(int)).max())}
        for cond in CAM_SPECS:
            sim.model.cam_pos[cid], sim.model.cam_quat[cid] = pos0, quat0
            info, _ = perturb._orbit_camera(env, perturb.load_spec(cond))
            o = env.env._get_observations(force_update=True)
            t, w = o["agentview_image"], o["robot0_eye_in_hand_image"]
            diff = np.abs(t.astype(int) - base_t.astype(int))
            rep[cond] = {
                "camera_pos": info["pos_after"],
                "agentview_mean_abs_diff": round(float(diff.mean()), 2),
                "agentview_share_of_pixels_changed_gt8": round(float((diff.max(-1) > 8).mean()), 3),
                "model_input_mean_abs_diff": round(float(np.abs(
                    _model_view(t).astype(int) - _model_view(base_t).astype(int)).mean()), 2),
                "wrist_max_abs_diff": int(np.abs(w.astype(int) - base_w.astype(int)).max()),
            }
        sim.model.cam_pos[cid], sim.model.cam_quat[cid] = pos0, quat0
        report[task_id] = {"language": task.language, "camera_only_vs_unchanged": rep}
        env.close()
    (out / "stills.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))

    def sheet(conds, path, title, annotate=False, wrist=False):
        W, lab, pad = 224, 34, 6
        rows = [(tid, kind) for tid in tasks for kind in (["table", "wrist"] if wrist else ["table"])]
        img = Image.new("RGB", (pad + len(conds) * (W + pad) + 150, 40 + len(rows) * (W + lab + pad)), "white")
        d = ImageDraw.Draw(img)
        d.text((pad, 8), title, fill="black")
        for ri, (tid, kind) in enumerate(rows):
            y = 40 + ri * (W + lab + pad)
            d.text((pad + len(conds) * (W + pad), y + lab + 4),
                   f"task {tid} ({kind})\n" + "\n".join(_wrap(suite.get_task(tid).language, 22)), fill="black")
            for ci, cond in enumerate(conds):
                x = pad + ci * (W + pad)
                cell = cells.get((tid, cond))
                if cell is None:
                    d.text((x, y + lab + 100), "not run on this task", fill="gray")
                    continue
                d.text((x, y + 4), _label(cond, cell["info"]), fill="black")
                tile = Image.fromarray(cell[kind])
                if annotate and kind == "table" and "circles" in cell:
                    td = ImageDraw.Draw(tile)
                    for px, colour in cell["circles"]:
                        td.line([(float(c), float(r)) for r, c in px], fill=colour, width=1)
                img.paste(tile, (x, y + lab))
        img.save(path)

    sheet(["unchanged"] + PLATE_SPECS, out / "sheet_exp5_plate.png",
          "Experiment 5, plate moved: the table image the model receives after the wait steps (turned 180 deg, 224 px)")
    sheet(["unchanged"] + PLATE_SPECS, out / "sheet_exp5_plate_annotated.png",
          "Same, with the plate's old spot (red, radius used by check()) and its new spot (green) drawn on", annotate=True)
    sheet(["unchanged"] + CAM_SPECS, out / "sheet_exp4_camera.png",
          "Experiment 4, table camera orbited: what the model receives after the wait steps (table and wrist, 224 px)",
          wrist=True)


def _label(cond, info):
    if info is None:
        return "unchanged"
    if info["kind"] == "move_object":
        return f"{cond}: plate moved {info['distance_m'] * 100:.0f} cm"
    return f"{cond}: camera orbited {info['azimuth_deg']:.0f} deg"


def _wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["plate-verify", "stills"])
    p.add_argument("--out", default=str(HERE / "runs" / "scene-check"))
    p.add_argument("--tasks", type=int, nargs="+", default=[0, 7])
    p.add_argument("--procs", type=int, default=5)
    a = p.parse_args()
    out = pathlib.Path(a.out)
    if a.what == "plate-verify":
        plate_verify(out, a.procs)
    else:
        stills(out, a.tasks)


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    main()
