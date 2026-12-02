# Source this before starting the policy server and before every LIBERO client:
#     source ~/vla_final/stage1/gpu_env.sh
#
# Why (measured by gpu-doctor on 2026-11-18, RTX 4070 SUPER 12,282 MiB under WSL2; Windows shares the card):
#   - JAX's default reserves 75% of the card (9.2 GB) at start. With openpi's pi05_libero server that pushed the
#     card's dedicated memory to its ceiling (10,890-11,362 MiB used, the server's process 9,428 MiB dedicated +
#     4,310 MiB in shared system memory) even with Windows using only ~1.2 GB, so any other GPU user (a Windows app,
#     another agent's MuJoCo window) makes Windows page our model out to system RAM and calls go from 0.15 s to
#     seconds (repro attempt 1, 2026-11-18 20:35: 0.2 s -> 7 s per call, then a dropped websocket).
#   - XLA_PYTHON_CLIENT_MEM_FRACTION=0.6 gives JAX a fixed 7.4 GB pool (the weights are 6.2 GiB in bfloat16). Measured:
#     the server then holds 7,586 MiB dedicated, the card sits at 8,780-9,174 MiB with the server alone and
#     9,559-10,050 MiB with two LIBERO clients, and a call takes 0.150-0.152 s (vs 0.229-0.242 s with JAX's default
#     or with preallocation off). If a future server needs more, JAX fails loudly with RESOURCE_EXHAUSTED instead of
#     spilling silently.
#   - Each LIBERO client with MUJOCO_GL=glx renders on the GPU through WSLg and takes ~410-490 MiB of it, whether or
#     not CUDA is visible to it.
#   - With JAX's default and two clients, Chrome on Windows growing by ~150-210 MB (21:24:49) was enough: the card
#     went to 11,313-11,370 MiB, the GPU sat at 100% busy at ~68 W (healthy: 165-180 W), and calls averaged 1.036 s.
#     The fraction above leaves ~1.2 GB of headroom with two clients; it does not survive Windows taking 3+ GB again
#     (measured: one call took 188 s), which is what start_server.sh's check and stage1/gpu_guard.py are for.
# The measurements are summarised in .stage/run/SCHEDULE.md (Check log, gpu-doctor) and library/environments.yaml.

# --- policy server (JAX) ---
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.6
unset XLA_PYTHON_CLIENT_PREALLOCATE XLA_PYTHON_CLIENT_ALLOCATOR   # keep the fixed, preallocated pool

# --- LIBERO clients (see stage1/README.md) ---
export MUJOCO_GL=glx
export LIBERO_CONFIG_PATH="$HOME/openpi/examples/libero/.libero_config"
case ":${PYTHONPATH:-}:" in
  *":$HOME/openpi/third_party/libero:"*) ;;
  *) export PYTHONPATH="${PYTHONPATH:+$PYTHONPATH:}$HOME/openpi/third_party/libero" ;;
esac

# --- shared ---
export POLICY_PORT=8011
# stage1/gpu_guard.py stops the clients when the mean of the last GUARD_WINDOW_CALLS model calls is above
# GUARD_MAX_CALL_S (healthy: 0.15-0.26 s), when no episode has finished for GUARD_STALL_S, or when an episode logs an
# error. It writes a WARN line when the card's used memory stays above GUARD_WARN_GPU_MIB (the ceiling we saw it
# saturate at is 11,290-11,882 MiB; healthy with two clients is at most 10,050 MiB).
export GUARD_MAX_CALL_S=999999   # 2026-12-02: user, "there should be no limit on gpu ... just close off other gpu
                                 # consumption work while working on the project". Slow calls no longer pause the queue;
                                 # if calls slow down, other GPU work gets closed instead. Before: 1.0 (healthy 0.15-0.26 s).
export GUARD_WINDOW_CALLS=20
export GUARD_STALL_S=300
export GUARD_WARN_GPU_MIB=11000
# start_server.sh refuses to start when the card already uses more than this before our server loads: 11,000 MiB
# minus the server's 7,586 MiB minus two clients' ~1,000 MiB, rounded down.
export GPU_MAX_USED_BEFORE_SERVER_MIB=   # 2026-12-02: empty = no check (same user words as GUARD_MAX_CALL_S above). Before:
                                        # 5200 (2026-11-26, "don't need the gpu to be 100% empty"), 3200 (2026-11-19), 2400.
