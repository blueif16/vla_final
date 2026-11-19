#!/usr/bin/env bash
# =============================================================================
# laundry/setup.sh: prepare a fresh rented GPU pod for the LeHome laundry trial
#
#   *** UNTESTED. Written 2026-11-18 from reading the code; it has never run. ***
#   *** Expect to fix things the first time. Log every fix in laundry/trial.md. ***
#
# What it does, in order:
#   0. preflight: GPU name, driver branch, disk, RAM, vCPUs; stops on a GPU
#      Isaac Sim doesn't support or a driver outside the 580 branch
#   1. system packages (apt), a dummy zenity, and a working Vulkan driver
#      inside the container (the camera-failure risk, see laundry/README.md)
#   2. uv
#   3. the winner's code (IliaLarchenko/lehome_solution) at pinned commits,
#      with openpi kept at the commit it pins (its own setup.sh moves openpi to main)
#   4. the policy venv (JAX, openpi) and the simulator venv (Isaac Sim 5.1.0,
#      the LeHome IsaacLab fork, lehome)
#   5. simulator assets and the lehome_sim checkpoint from Hugging Face, pinned
#   6. checks, and a manifest of every version for our records
#
# It follows lehome_solution's own setup.sh (commit ca73828), steps 1-6, with
# three changes: everything is pinned, openpi is not moved to main, and the
# Vulkan step has a fallback for containers where the driver's graphics
# libraries are missing.
#
# Usage (on the pod, as root, after cloning our repo to /workspace/vla_final):
#   bash /workspace/vla_final/laundry/setup.sh 2>&1 | tee /workspace/setup.log
# Environment knobs:
#   WORK=/workspace          where everything goes (keep it on the volume disk)
#   ALLOW_ANY_DRIVER=1       continue even if the driver is not 580.x
#   SKIP_ASSETS=1            don't download assets or the checkpoint
# No accounts or tokens are needed: every download here is public.
# =============================================================================
set -euo pipefail

WORK="${WORK:-/workspace}"
SOL="$WORK/lehome_solution"
CHAL="$SOL/lehome-challenge"
MANIFEST="$WORK/laundry_manifest.txt"

# Pins (all read 2026-11-18; see library/environments.yaml)
LEHOME_SOLUTION_COMMIT=ca73828d82b61ad6cf60a0069f67892359a902d7   # HEAD on 2026-11-18
OPENPI_COMMIT=c23745b5ad24e98f66967ea795a07b2588ed6c79            # lehome_solution's submodule pin
LEHOME_FORK_COMMIT=5ea947ed83abf414180f4c503dbb31b9d6aa39f8       # lehome_solution's submodule pin (the author's fork)
ISAACLAB_FORK_COMMIT=69f6fa548c3a3520e3cb26ed24bb8abe60baeef3     # lehome-official/IsaacLab HEAD on 2026-11-18
ASSETS_REV=bea65fd960ad5a1bb3bd3fa77164b28001c08ef9               # lehome/asset_challenge
CKPT_REV=79dcf9e5153c88a56186419d8c71654e50311c15                 # IliaLarchenko/lehome_sim
WARP_PIN=1.12.1                                                   # from lehome_solution setup.sh:289-292

export UV_CACHE_DIR="$WORK/.uv-cache"   # same disk as the venvs, so uv can hard-link
export HF_HOME="$WORK/.hf"
export GIT_LFS_SKIP_SMUDGE=1
export DEBIAN_FRONTEND=noninteractive
export PATH="$HOME/.local/bin:$PATH"

step() { echo; echo "=== [$1] $2 ==="; }
ok()   { echo "  ok: $1"; }
warn() { echo "  WARNING: $1"; }
die()  { echo "  STOP: $1"; exit 1; }

mkdir -p "$WORK"
: > "$MANIFEST"
note() { echo "$1" | tee -a "$MANIFEST"; }

# -----------------------------------------------------------------------------
step 0 "Preflight"
# -----------------------------------------------------------------------------
command -v nvidia-smi >/dev/null || die "nvidia-smi not found; this pod has no GPU driver visible"
GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
DRIVER=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
VRAM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader | head -1)
note "date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
note "gpu: $GPU_NAME ($VRAM)"
note "driver: $DRIVER"
note "cuda_reported: $(nvidia-smi | grep -o 'CUDA Version: [0-9.]*' | head -1)"
note "vcpus: $(nproc)  ram: $(free -g | awk '/Mem:/{print $2}') GB"
note "disk_free_work: $(df -BG --output=avail "$WORK" | tail -1 | tr -d ' ')"
note "NVIDIA_DRIVER_CAPABILITIES: ${NVIDIA_DRIVER_CAPABILITIES:-<unset>}"
note "CUDA_VISIBLE_DEVICES: ${CUDA_VISIBLE_DEVICES:-<unset>}"

# Isaac Sim 5.1.0 requirements page: "GPUs without RT Cores (A100, H100) are not supported."
case "$GPU_NAME" in
  *A100*|*H100*) die "$GPU_NAME has no RT cores; Isaac Sim 5.1 does not support it" ;;
esac
# NVIDIA's replies on the camera failures (forum t/366918, IsaacLab#4951) both say
# Isaac Sim 5.1.0 needs a 580-branch driver, e.g. 580.65.06 (the tested version).
case "$DRIVER" in
  580.*) ok "driver $DRIVER is on the 580 branch" ;;
  *) if [ "${ALLOW_ANY_DRIVER:-0}" = 1 ]; then
       warn "driver $DRIVER is not 580.x; cameras may crash or hang (continuing because ALLOW_ANY_DRIVER=1)"
     else
       die "driver $DRIVER is not 580.x. Stop this pod and pick a host with CUDA 13.0 (or set ALLOW_ANY_DRIVER=1)"
     fi ;;
esac
[ "$DRIVER" = "580.65.06" ] || warn "driver is $DRIVER, not 580.65.06 (the version Isaac Sim 5.1.0 lists as tested)"
AVAIL_GB=$(df -BG --output=avail "$WORK" | tail -1 | tr -dc 0-9)
[ "$AVAIL_GB" -ge 90 ] || die "only ${AVAIL_GB} GB free in $WORK; give the pod a bigger volume (our estimate: 120 GB)"

# -----------------------------------------------------------------------------
step 1 "System packages and Vulkan"
# -----------------------------------------------------------------------------
apt-get update -qq
# lehome_solution setup.sh:71-75 plus the server list in lehome-challenge docs/installation.md
apt-get install -y -qq \
  git git-lfs curl wget ca-certificates build-essential cmake ninja-build pkg-config python3-dev \
  libgl1-mesa-dev libglfw3 libglfw3-dev libglew-dev xorg-dev libxi-dev libxinerama-dev \
  libglu1-mesa libgl1 libegl1 libxrandr2 libxinerama1 libxcursor1 libxi6 libxext6 libx11-6 \
  libvulkan1 vulkan-tools ffmpeg htop rsync python3-venv python3-pip > /dev/null
git lfs install --skip-smudge > /dev/null 2>&1 || true
ok "apt packages"

# Isaac Sim calls zenity for dialogs, which blocks a headless run (lehome_solution setup.sh:119-126)
printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/zenity && chmod +x /usr/local/bin/zenity
ok "dummy zenity"

vulkan_has_nvidia() { vulkaninfo --summary 2>/dev/null | grep -qi "NVIDIA"; }

if vulkan_has_nvidia; then
  ok "Vulkan already sees the NVIDIA GPU"
else
  warn "Vulkan does not see the NVIDIA GPU. The container is missing the driver's graphics libraries."
  warn "Best fix is at pod creation: set NVIDIA_DRIVER_CAPABILITIES=all (trial.md step 1). Trying in-container fixes."
  VER="$DRIVER"; MAJOR="${VER%%.*}"
  # Fix A (what lehome_solution setup.sh:79-117 does): the distro/CUDA-repo package at the exact driver version.
  if ! apt-cache policy "libnvidia-gl-$MAJOR" | grep -q "$VER"; then
    # add NVIDIA's CUDA apt repo, which carries many exact driver versions
    . /etc/os-release
    REPO="ubuntu${VERSION_ID//./}"
    wget -q "https://developer.download.nvidia.com/compute/cuda/repos/$REPO/x86_64/cuda-keyring_1.1-1_all.deb" -O /tmp/cuda-keyring.deb \
      && dpkg -i /tmp/cuda-keyring.deb > /dev/null && apt-get update -qq || warn "could not add the CUDA apt repo"
  fi
  PKGVER=$(apt-cache madison "libnvidia-gl-$MAJOR" 2>/dev/null | awk -v v="$VER" '$3 ~ "^"v"-" {print $3; exit}')
  if [ -n "$PKGVER" ]; then
    apt-get install -y -qq --allow-downgrades "libnvidia-gl-$MAJOR=$PKGVER" > /dev/null || warn "libnvidia-gl-$MAJOR=$PKGVER failed"
  else
    warn "no libnvidia-gl-$MAJOR package at exactly $VER"
  fi
  # Fix B: take the user-space graphics libraries from NVIDIA's own installer for
  # exactly this driver version, without touching the kernel module.
  if ! vulkan_has_nvidia; then
    RUNFILE="NVIDIA-Linux-x86_64-$VER.run"
    wget -q "https://us.download.nvidia.com/XFree86/Linux-x86_64/$VER/$RUNFILE" -O "/tmp/$RUNFILE" \
      || die "could not download $RUNFILE; fix Vulkan by hand (trial.md, 'If something fails')"
    rm -rf "/tmp/nv-$VER" && sh "/tmp/$RUNFILE" --extract-only --target "/tmp/nv-$VER" > /dev/null
    LIBDIR=/usr/lib/x86_64-linux-gnu
    for lib in libGLX_nvidia libEGL_nvidia libGLESv2_nvidia libGLESv1_CM_nvidia libnvidia-glcore \
               libnvidia-tls libnvidia-glsi libnvidia-glvkspirv libnvidia-gpucomp libnvidia-rtcore \
               libnvoptix libnvidia-eglcore libnvidia-allocator; do
      f="/tmp/nv-$VER/$lib.so.$VER"
      [ -f "$f" ] && [ ! -e "$LIBDIR/$lib.so.$VER" ] && cp "$f" "$LIBDIR/"
    done
    ln -sf "$LIBDIR/libGLX_nvidia.so.$VER" "$LIBDIR/libGLX_nvidia.so.0"
    ln -sf "$LIBDIR/libEGL_nvidia.so.$VER" "$LIBDIR/libEGL_nvidia.so.0"
    [ -f "$LIBDIR/libnvoptix.so.$VER" ] && ln -sf "$LIBDIR/libnvoptix.so.$VER" "$LIBDIR/libnvoptix.so.1"
    mkdir -p /usr/share/vulkan/icd.d /usr/share/glvnd/egl_vendor.d
    [ -f "/tmp/nv-$VER/nvidia_icd.json" ] && cp "/tmp/nv-$VER/nvidia_icd.json" /usr/share/vulkan/icd.d/nvidia_icd.json
    [ -f "/tmp/nv-$VER/10_nvidia.json" ] && cp "/tmp/nv-$VER/10_nvidia.json" /usr/share/glvnd/egl_vendor.d/10_nvidia.json
    ldconfig
  fi
  vulkan_has_nvidia || die "Vulkan still does not see the GPU. Isaac Sim cameras cannot work. See trial.md, 'If something fails'"
  ok "Vulkan now sees the NVIDIA GPU"
fi
note "vulkan: $(vulkaninfo --summary 2>/dev/null | grep -m1 -i 'deviceName' | sed 's/^ *//')"

# -----------------------------------------------------------------------------
step 2 "uv"
# -----------------------------------------------------------------------------
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
note "uv: $(uv --version)"

# -----------------------------------------------------------------------------
step 3 "Code at pinned commits"
# -----------------------------------------------------------------------------
if [ ! -d "$SOL/.git" ]; then
  git clone https://github.com/IliaLarchenko/lehome_solution "$SOL"
fi
git -C "$SOL" fetch -q origin
git -C "$SOL" checkout -q "$LEHOME_SOLUTION_COMMIT"
# Non-recursive on purpose, like lehome_solution setup.sh step 3. Unlike that script,
# we do NOT check out openpi's main branch afterwards: the pinned commit stays.
git -C "$SOL" submodule update --init openpi lehome-challenge
[ "$(git -C "$SOL/openpi" rev-parse HEAD)" = "$OPENPI_COMMIT" ] || die "openpi is not at $OPENPI_COMMIT"
[ "$(git -C "$CHAL" rev-parse HEAD)" = "$LEHOME_FORK_COMMIT" ] || die "lehome-challenge is not at $LEHOME_FORK_COMMIT"
if [ ! -d "$CHAL/third_party/IsaacLab/.git" ]; then
  git clone https://github.com/lehome-official/IsaacLab.git "$CHAL/third_party/IsaacLab"
fi
git -C "$CHAL/third_party/IsaacLab" checkout -q "$ISAACLAB_FORK_COMMIT"
note "lehome_solution: $(git -C "$SOL" rev-parse HEAD)"
note "openpi: $(git -C "$SOL/openpi" rev-parse HEAD)"
note "lehome-challenge (fork): $(git -C "$CHAL" rev-parse HEAD)"
note "IsaacLab fork: $(git -C "$CHAL/third_party/IsaacLab" rev-parse HEAD)"

# -----------------------------------------------------------------------------
step 4 "Python environments"
# -----------------------------------------------------------------------------
# 4a. Policy venv (lehome_solution setup.sh step 4)
cd "$SOL"
uv sync
uv pip install toml
uv pip install --no-deps -e lehome-challenge/source/lehome/
# torch 2.7 needs torchcodec 0.5 (lehome_solution setup.sh:209-225)
uv pip install "torchcodec==0.5" --index-url https://download.pytorch.org/whl/cu126 || warn "torchcodec reinstall failed"
ok "policy venv: $SOL/.venv"

# 4b. Simulator venv (lehome_solution setup.sh step 5). uv.lock fetches the Isaac Sim
# wheels (about 4.7 GB) from pypi.nvidia.cn; that host answered from the US on 2026-11-18.
cd "$CHAL"
uv sync
EULA="$CHAL/.venv/lib/python3.11/site-packages/isaacsim/kit/EULA_ACCEPTED"
mkdir -p "$(dirname "$EULA")" && echo yes > "$EULA"
VENV_PY="$CHAL/.venv/bin/python"
set +u; source "$CHAL/.venv/bin/activate"; set -u
"$CHAL/third_party/IsaacLab/isaaclab.sh" -i none || warn "isaaclab.sh -i none reported errors (the author's script ignores them too; the next lines install what eval needs)"
set +u; deactivate; set -u
uv pip install "setuptools<70" wheel --python "$VENV_PY"
uv pip install flatdict==4.0.1 --no-build-isolation --python "$VENV_PY"
uv pip install -e "$CHAL/third_party/IsaacLab/source/isaaclab" --python "$VENV_PY"
uv pip install -e "$CHAL/source/lehome" --python "$VENV_PY"
uv pip install "warp-lang==$WARP_PIN" --python "$VENV_PY"
ok "simulator venv: $CHAL/.venv"

# -----------------------------------------------------------------------------
step 5 "Assets and checkpoint (public, pinned)"
# -----------------------------------------------------------------------------
cd "$SOL"
hf_dl() {  # the newer CLI is `hf`; older huggingface_hub only has huggingface-cli
  if uv run hf --help >/dev/null 2>&1; then uv run hf download "$@"; else uv run huggingface-cli download "$@"; fi
}
if [ "${SKIP_ASSETS:-0}" != 1 ]; then
  [ -d "$CHAL/Assets/objects/Challenge_Garment/Release" ] || \
    hf_dl lehome/asset_challenge --repo-type dataset --revision "$ASSETS_REV" --local-dir "$CHAL/Assets"
  [ -d "$SOL/outputs/checkpoints/lehome_sim/params" ] || \
    hf_dl IliaLarchenko/lehome_sim --revision "$CKPT_REV" --local-dir "$SOL/outputs/checkpoints/lehome_sim"
  N_GARMENTS=$(find "$CHAL/Assets/objects/Challenge_Garment/Release" -mindepth 2 -maxdepth 2 -type d -name '*_Seen_*' | wc -l)
  note "assets: $ASSETS_REV, seen garments found: $N_GARMENTS (expected 40)"
  note "checkpoint: $CKPT_REV, size: $(du -sb "$SOL/outputs/checkpoints/lehome_sim" | cut -f1) bytes (expected about 10501280776)"
fi

# -----------------------------------------------------------------------------
step 6 "Checks"
# -----------------------------------------------------------------------------
cd "$SOL"
uv run python -c "
import lehome_solution, lehome, openpi, lerobot, jax
print('  policy venv imports ok; jax', jax.__version__, 'devices', jax.devices())
from lehome_solution.training.config import get_config
get_config('pi_modified_bc_rl'); print('  config pi_modified_bc_rl ok')
" || warn "policy venv check failed"
"$VENV_PY" -c "import isaacsim; print('  isaacsim import ok')" || warn "isaacsim import failed"
note "isaacsim: $(uv pip show isaacsim --python "$VENV_PY" 2>/dev/null | awk '/^Version/{print $2}')"
note "warp-lang: $(uv pip show warp-lang --python "$VENV_PY" 2>/dev/null | awk '/^Version/{print $2}')"
note "jax: $(uv run python -c 'import jax; print(jax.__version__)' 2>/dev/null)"
note "disk_used_work: $(du -sh "$WORK" 2>/dev/null | cut -f1)"

# Env for later shells (trial.md sources this)
cat > "$WORK/laundry_env.sh" <<ENV
export PATH="\$HOME/.local/bin:\$PATH"
export UV_CACHE_DIR="$UV_CACHE_DIR"
export HF_HOME="$HF_HOME"
export OMNI_KIT_ACCEPT_EULA=YES
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/nvidia_icd.json
export __GLX_VENDOR_LIBRARY_NAME=nvidia
cd "$SOL"
ENV

echo
echo "Setup finished. Manifest: $MANIFEST"
echo "Next: source $WORK/laundry_env.sh, then trial.md step 4 (camera smoke test)."
