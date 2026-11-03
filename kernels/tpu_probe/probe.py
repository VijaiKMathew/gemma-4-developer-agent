# TPU feasibility probe for gemma-4 QAT serving (kaggle TPU VM, v3-8 style).
# Goal: answer, with printed evidence, whether ANY serving path exists for
# gemma-4-31b-it-qat-w4a16-ct on the Kaggle TPU runtime. Fail fast per step.
import json
import time
import traceback
from pathlib import Path

OUT = Path("/kaggle/working"); OUT.mkdir(parents=True, exist_ok=True)
REPORT = {}

def step(name, fn):
    t0 = time.time()
    try:
        REPORT[name] = {"ok": True, "info": fn(), "s": round(time.time() - t0, 1)}
    except BaseException as e:  # noqa: BLE001 - probe: capture everything
        REPORT[name] = {"ok": False, "error": f"{type(e).__name__}: {e}",
                        "trace": traceback.format_exc()[-1500:], "s": round(time.time() - t0, 1)}
    print(f"[{'OK' if REPORT[name]['ok'] else 'FAIL'}] {name}: {REPORT[name].get('info', REPORT[name]['error'])[:200]}", flush=True)
    (OUT / "probe.json").write_text(json.dumps(REPORT, indent=1))

def tpu():
    import torch
    import torch_xla
    import torch_xla.core.xla_model as xm
    _ = torch_xla  # importing the package is itself the probe
    return {"torch": torch.__version__, "xla_devices": len(xm.get_xla_supported_devices())}

def vllm():
    import vllm
    return {"vllm": vllm.__version__}

def model_config():
    import json as j
    p = Path("/kaggle/input/models/google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/2/config.json")
    if not p.exists():
        cand = list(Path("/kaggle/input/models").glob("**/config.json"))[:5]
        return {"missing": str(p), "candidates": [str(c) for c in cand]}
    cfg = j.loads(p.read_text())
    return {"architectures": cfg.get("architectures"), "model_type": cfg.get("model_type"),
            "quant": {k: cfg[k] for k in cfg if "quant" in k.lower() or "compressed" in k.lower()},
            "layers": cfg.get("num_hidden_layers"), "hidden": cfg.get("hidden_size")}

def vllm_tpu_load():
    from vllm import LLM
    path = None
    for cand in Path("/kaggle/input/models").glob("**/gemma-4-31b*/**"):
        if (cand / "config.json").exists():
            path = cand; break
    assert path, "checkpoint not found under /kaggle/input/models"
    # TPU backend via device auto-detect; short load, tiny probe only (no generation)
    LLM(model=str(path), max_model_len=4096, enforce_eager=True)
    return {"loaded_model": path.name}

def transformax_fallback():
    import torch_xla.runtime as xr
    xr.initialize_runtime()
    import torch
    a = torch.ones(4, device="xla"); b = a.sum()
    return {"xla_sum": int(b.item())}

step("tpu_runtime", tpu)
step("vllm_version", vllm)
step("checkpoint_config", model_config)
step("xla_compute", transformax_fallback)
step("vllm_tpu_load_31b", vllm_tpu_load)
(OUT / "probe.json").write_text(json.dumps(REPORT, indent=1))
print("PROBE DONE")
