"""Versioned, pickle-free exports. JSON/NPZ preserve complete simulation inputs."""

import csv
import io
import json

import numpy as np

from .forcing import Music
from .model import Kick, Result, Simulation


def export_json(result):
    return json.dumps(
        {**result.metadata(), "t": result.t.tolist(), "theta": result.theta.tolist()},
        allow_nan=False,
        indent=2,
    ).encode()


def export_npz(result):
    buffer = io.BytesIO()
    np.savez_compressed(
        buffer, t=result.t, theta=result.theta, metadata=json.dumps(result.metadata())
    )
    return buffer.getvalue()


def export_csv(result):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["time_s"] + [f"theta_{i}_rad" for i in range(result.theta.shape[1])])
    writer.writerows(np.column_stack([result.t, result.theta]))
    return buffer.getvalue().encode()


def _decode(metadata, t, theta):
    if metadata.get("schema_version") != 1 or metadata.get("model") != "attractive-positive-sine":
        raise ValueError("Unsupported export schema/model.")
    c = dict(metadata["config"])
    c["music"] = Music(**c["music"])
    c["kick"] = Kick(**c["kick"]) if c["kick"] else None
    config = Simulation(**c)
    config.validate()
    t, theta = np.asarray(t), np.asarray(theta)
    if (
        t.ndim != 1
        or len(t) < 2
        or theta.shape != (len(t), len(config.h))
        or not np.isfinite(t).all()
        or not np.isfinite(theta).all()
        or not np.all(np.diff(t) > 0)
    ):
        raise ValueError("Invalid exported trajectory.")
    return Result(t, theta, config, int(metadata["nfev"]))


def import_json(data):
    d = json.loads(data)
    return _decode(d, d["t"], d["theta"])


def import_npz(data):
    with np.load(io.BytesIO(data), allow_pickle=False) as z:
        return _decode(json.loads(str(z["metadata"])), z["t"], z["theta"])


def import_csv(data):
    """CSV is a trajectory-only interchange; use JSON/NPZ for re-simulation."""
    a = np.loadtxt(io.BytesIO(data), delimiter=",", skiprows=1, ndmin=2)
    return a[:, 0], a[:, 1:]
