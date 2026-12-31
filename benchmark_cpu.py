"""Single-thread shape benchmark. No experimental labels or private data are needed."""
import os
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","BLIS_NUM_THREADS"):
    os.environ[key] = "1"
import json
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter
import numpy as np

SEED = 41
EPOCHS = 120
BATCH = 32
EMA = 0.98



def initialize(features, frames, controls):
    rng = np.random.default_rng(SEED)
    latent = min(8, features)
    def weight(inputs, outputs):
        limit = np.sqrt(6 / (inputs + outputs))
        return rng.uniform(-limit, limit, (inputs, outputs))
    return dict(E=weight(features, latent), eb=np.zeros(latent),
                H=weight(frames * latent + controls, 64), hb=np.zeros(64),
                P=weight(64, latent), pb=np.zeros(latent),
                D=weight(latent, features), db=np.zeros(features))


def forecast(w, prefix, controls):
    frames = np.tanh(prefix @ w["E"] + w["eb"])
    context = np.column_stack((frames.reshape(len(frames), -1), controls))
    hidden = np.tanh(context @ w["H"] + w["hb"])
    return hidden @ w["P"] + w["pb"], (frames, context, hidden)


def objective(w, teacher, prefix, controls, future, method):
    # Both models learn the same future-state autoencoder as an auxiliary task.
    online = np.tanh(future @ w["E"] + w["eb"])
    residual = online @ w["D"] + w["db"] - future
    loss = np.mean(residual ** 2)
    rec = 2 * residual / residual.size
    grad = dict(D=online.T @ rec, db=rec.sum(0))
    back = (rec @ w["D"].T) * (1 - online ** 2)
    grad.update(E=future.T @ back, eb=back.sum(0))

    pred, (frames, context, hidden) = forecast(w, prefix, controls)
    if method == "jepa":
        # Stop-gradient target. The teacher moves only through the EMA update.
        target = np.tanh(future @ teacher["E"] + teacher["eb"])
        error = pred - target
        dz = 2 * error / error.size
    else:
        error = pred @ w["D"] + w["db"] - future
        dy = 2 * error / error.size
        grad["D"] += pred.T @ dy
        grad["db"] += dy.sum(0)
        dz = dy @ w["D"].T
    loss += np.mean(error ** 2)
    dh = (dz @ w["P"].T) * (1 - hidden ** 2)
    grad.update(P=hidden.T @ dz, pb=dz.sum(0), H=context.T @ dh, hb=dh.sum(0))
    dframes = (dh @ w["H"].T)[:, :frames.shape[1] * frames.shape[2]].reshape(frames.shape)
    dframes *= 1 - frames ** 2
    grad["E"] += prefix.reshape(-1, prefix.shape[-1]).T @ dframes.reshape(-1, frames.shape[-1])
    grad["eb"] += dframes.sum(axis=(0, 1))
    return loss, grad


def optimize(prefix, controls, future, method, epochs=EPOCHS):
    w = initialize(future.shape[1], prefix.shape[1], controls.shape[1])
    teacher = {k: w[k].copy() for k in ("E", "eb")}
    first = {k: np.zeros_like(v) for k, v in w.items()}
    second = {k: np.zeros_like(v) for k, v in w.items()}
    rng = np.random.default_rng(SEED)
    step = 0
    for epoch in range(1, epochs + 1):
        order = rng.permutation(len(future))
        for start in range(0, len(order), BATCH):
            idx = order[start:start + BATCH]
            loss, grads = objective(w, teacher, prefix[idx], controls[idx], future[idx], method)
            if not np.isfinite(loss):
                raise ValueError(f"Nonfinite {method} loss in epoch {epoch}")
            step += 1
            for key, g in grads.items():
                first[key] = .9 * first[key] + .1 * g
                second[key] = .999 * second[key] + .001 * g * g
                w[key] -= .001 * (first[key] / (1 - .9 ** step)) / (
                    np.sqrt(second[key] / (1 - .999 ** step)) + 1e-8)
            if method == "jepa":
                for key in teacher:
                    teacher[key] = EMA * teacher[key] + (1 - EMA) * w[key]
    return w, teacher



def peak_mib():
    if sys.platform == "win32":
        import ctypes as ct
        class Memory(ct.Structure):
            _fields_ = [("size",ct.c_uint32), ("faults",ct.c_uint32),
                        ("peak",ct.c_size_t), ("others",ct.c_size_t*7)]
        m = Memory()
        m.size = ct.sizeof(m)
        if not ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(m),m.size):
            raise OSError("Cannot read process peak working set")
        return m.peak / 2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 1024)


def run(domain):
    d, c = {"arm": (8,9), "load": (12,8)}[domain]
    r = np.random.default_rng(41)
    x, a, y = (r.standard_normal(shape) for shape in [(150,11,d),(150,c),(150,d)])
    start = perf_counter()
    w, teacher = optimize(x, a, y, "jepa")
    train = perf_counter()-start
    del teacher
    inputs, controls = x[:1], a[:1]
    def predict():
        code, _ = forecast(w, inputs, controls)
        return code @ w["D"] + w["db"]
    for _ in range(100):
        assert np.isfinite(predict()).all()
    start = perf_counter()
    for _ in range(10000):
        predict()
    us = (perf_counter()-start)*100
    return dict(fit_seconds=train, forecast_us=us, peak_MiB=peak_mib(),
                parameters=sum(v.size for v in w.values()),
                weight_bytes=sum(v.nbytes for v in w.values()))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        print(json.dumps(run(sys.argv[1])))
    else:
        cpu = platform.processor()
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0]
        result = dict(cpu=cpu, os=platform.system(), python=platform.python_version(), numpy=np.__version__)
        for domain in ("arm","load"):
            samples = [json.loads(subprocess.check_output([sys.executable,__file__,domain])) for _ in range(5)]
            result[domain] = dict(samples=samples, median={key:median(s[key] for s in samples) for key in samples[0]})
        print(json.dumps(result,indent=2))
