"""Serve pi05_libero like openpi's scripts/serve_policy.py --env LIBERO, plus two per-request switches our
experiments need.

  "num_steps": int   how many refinement steps the action expert takes to turn noise into the 10-action chunk
                     (openpi's default is 10; experiment 6). Passed to the model's sampler as a value, so one compiled
                     program answers every step count (JAX compiles it once, on the first request that carries it).
  "mask_text": true  hide every text token from the model: after openpi's input transforms, the tokenized prompt and
                     its mask are set to zeros, as LIBERO-CF's released openpi-cf/scripts/serve_policy_TF.py does by
                     default (uncond_empty_prompt=False). The model then attends to the images only, not even <bos>
                     (experiment 1, "blank-masked").

A request with neither key runs exactly as openpi's server: the same create_trained_policy call as
create_default_policy(EnvMode.LIBERO) with default_prompt=None, the policy's own default sampler arguments (empty for
this config), its own input transform, and an unchanged response. Requests are answered one at a time
(WebsocketPolicyServer calls infer synchronously inside its event loop), so switching per request is safe.

Requests that carry a switch get it echoed in the response ("num_steps", "mask_text", "prompt_mask_sum": how many text
tokens the model was allowed to see), so the client can refuse to log an episode the server didn't run as asked.
At start-up --self-test (on by default) checks with the same noise that mask_text makes the actions independent of the
sentence, that unmasked sentences still change them, and that num_steps=10 sent explicitly equals the default; the
results go to the log and into the server metadata ("self_test"), which clients check before using a switch.

Runs in openpi's own environment:
    cd ~/openpi && uv run python ~/vla_final/stage1/serve_policy.py --port 8011
"""

import dataclasses
import logging

import numpy as np
from openpi.policies import policy_config
from openpi.serving import websocket_policy_server
from openpi.training import config as _config
import tyro

CHECKPOINT = "gs://openpi-assets/checkpoints/pi05_libero"  # same as openpi's default for --env LIBERO
CONFIG = "pi05_libero"
SWITCHES_VERSION = 2  # bumped when the per-request switches change; clients log it


@dataclasses.dataclass
class Args:
    port: int = 8011
    self_test: bool = True


class ExperimentPolicy:
    """Applies a request's "num_steps" / "mask_text" for that request only; otherwise calls the policy unchanged."""

    def __init__(self, policy):
        self._policy = policy
        # What the stock policy uses; restored after every request.
        self._default_sample_kwargs = dict(policy._sample_kwargs)
        self._default_input_transform = policy._input_transform
        self._default_sample_actions = policy._sample_actions
        self._logged_mask = False
        self._last_prompt_mask_sum = None

    def _masked_input_transform(self, data):
        data = self._default_input_transform(data)
        before = int(np.sum(data["tokenized_prompt_mask"]))
        data["tokenized_prompt"] = np.zeros_like(data["tokenized_prompt"])
        data["tokenized_prompt_mask"] = np.zeros_like(data["tokenized_prompt_mask"])
        if not self._logged_mask:
            logging.info("mask_text: %d text tokens were visible, now 0 (first masked request)", before)
        return data

    def _watching_sample_actions(self, rng, observation, **kwargs):
        # Reads the mask from the Observation the jitted model is called with, i.e. what reaches the model.
        self._last_prompt_mask_sum = int(np.sum(np.asarray(observation.tokenized_prompt_mask)))
        if not self._logged_mask:
            logging.info("mask_text: tokenized_prompt_mask sum reaching the model = %d", self._last_prompt_mask_sum)
            self._logged_mask = True
        return self._default_sample_actions(rng, observation, **kwargs)

    def infer(self, obs: dict) -> dict:
        num_steps = obs.pop("num_steps", None)
        mask_text = bool(obs.pop("mask_text", False))
        if num_steps is None and not mask_text:
            return self._policy.infer(obs)

        if num_steps is not None:
            self._policy._sample_kwargs = {**self._default_sample_kwargs, "num_steps": int(num_steps)}
        if mask_text:
            self._policy._input_transform = self._masked_input_transform
            self._policy._sample_actions = self._watching_sample_actions
        try:
            out = self._policy.infer(obs)
        finally:
            self._policy._sample_kwargs = self._default_sample_kwargs
            self._policy._input_transform = self._default_input_transform
            self._policy._sample_actions = self._default_sample_actions
        if num_steps is not None:
            out["num_steps"] = int(num_steps)
        if mask_text:
            out["mask_text"] = True
            out["prompt_mask_sum"] = self._last_prompt_mask_sum
        return out

    @property
    def metadata(self):
        return self._policy.metadata


def self_test(policy: ExperimentPolicy) -> dict:
    """Same noise and images, different sentences: masked answers must match, unmasked ones must differ.

    The noise is fixed by resetting the policy's random key before each call (not by passing `noise`, which would
    compile extra variants of the model that real requests never use)."""
    import jax

    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, (224, 224, 3), dtype=np.uint8)
    wrist = rng.integers(0, 256, (224, 224, 3), dtype=np.uint8)

    def obs(prompt, **switches):
        return {"observation/image": img, "observation/wrist_image": wrist,
                "observation/state": np.zeros(8, dtype=np.float32), "prompt": prompt, **switches}

    def call(o):
        policy._policy._rng = jax.random.key(1234)
        return policy.infer(o)

    a1 = "put the black bowl on the plate"
    a2 = "open the middle drawer of the cabinet"
    plain1 = call(obs(a1))["actions"]
    plain2 = call(obs(a2))["actions"]
    m1 = call(obs(a1, mask_text=True))
    m2 = call(obs(a2, mask_text=True))
    m3 = call(obs("", mask_text=True))
    s10 = call(obs(a1, num_steps=10))["actions"]
    s1 = call(obs(a1, num_steps=1))["actions"]
    plain1_again = call(obs(a1))["actions"]
    res = {
        "unmasked_sentences_differ_max_abs": float(np.max(np.abs(plain1 - plain2))),
        "masked_sentences_differ_max_abs": float(max(np.max(np.abs(m1["actions"] - m2["actions"])),
                                                     np.max(np.abs(m1["actions"] - m3["actions"])))),
        "masked_prompt_mask_sum": m1["prompt_mask_sum"],
        "steps10_vs_default_max_abs": float(np.max(np.abs(s10 - plain1))),
        "steps1_vs_default_max_abs": float(np.max(np.abs(s1 - plain1))),
        "default_repeat_max_abs": float(np.max(np.abs(plain1_again - plain1))),
    }
    res["mask_text_ok"] = bool(res["masked_sentences_differ_max_abs"] < 1e-4 and res["masked_prompt_mask_sum"] == 0
                               and res["unmasked_sentences_differ_max_abs"] > 1e-3)
    res["num_steps_ok"] = bool(res["steps10_vs_default_max_abs"] < 1e-2 and res["steps1_vs_default_max_abs"] > 1e-3)
    logging.info("SELFTEST %s", res)
    return res


def main(args: Args) -> None:
    policy = policy_config.create_trained_policy(_config.get_config(CONFIG), CHECKPOINT)
    wrapped = ExperimentPolicy(policy)
    metadata = dict(policy.metadata or {})
    metadata["experiment_switches"] = {"version": SWITCHES_VERSION, "num_steps": True, "mask_text": True}
    if args.self_test:
        saved_rng = policy._rng  # the self-test's calls must not shift the noise of real requests
        try:
            metadata["self_test"] = self_test(wrapped)
        except Exception as e:  # never keep the stock path from serving; switches stay unverified
            logging.exception("SELFTEST failed to run")
            metadata["self_test"] = {"error": repr(e), "mask_text_ok": False, "num_steps_ok": False}
        policy._rng = saved_rng
    server = websocket_policy_server.WebsocketPolicyServer(
        policy=wrapped, host="0.0.0.0", port=args.port, metadata=metadata
    )
    server.serve_forever()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, force=True)
    main(tyro.cli(Args))
