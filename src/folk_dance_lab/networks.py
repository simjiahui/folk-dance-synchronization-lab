"""Undirected weighted networks. No self loops, row normalization, or hidden scaling."""

import networkx as nx
import numpy as np


def validate_adjacency(a):
    a = np.asarray(a, dtype=float)
    if (
        a.ndim != 2
        or a.shape[0] != a.shape[1]
        or a.shape[0] < 2
        or not np.isfinite(a).all()
        or np.any(a < 0)
        or not np.allclose(a, a.T, atol=1e-12, rtol=0)
        or not np.allclose(np.diag(a), 0, atol=1e-12, rtol=0)
    ):
        raise ValueError("Adjacency must be finite, symmetric, nonnegative, loop-free, N >= 2.")
    return a.copy()


def contact_graph(n, kind="cycle"):
    if not isinstance(n, int) or not 2 <= n <= 100:
        raise ValueError("Use 2–100 dancers.")
    if kind == "path":
        g = nx.path_graph(n)
    elif kind == "cycle":
        g = nx.cycle_graph(n) if n > 2 else nx.path_graph(n)
    elif kind == "pairs":
        g = nx.empty_graph(n)
        g.add_edges_from((i, i + 1) for i in range(0, n - 1, 2))
    else:
        raise ValueError("Unknown formation.")
    return nx.to_numpy_array(g, nodelist=range(n))


def visual_graph(n, kind="none"):
    """Visual links are a separate channel; shared contact/visual edges are additive."""
    if kind == "none":
        return np.zeros((n, n))
    if kind == "all-to-all":
        return np.ones((n, n)) - np.eye(n)
    if kind == "second-neighbors":
        g = nx.empty_graph(n)
        g.add_edges_from((i, (i + 2) % n) for i in range(n) if (i + 2) % n != i)
        return nx.to_numpy_array(g)
    raise ValueError("Unknown visual graph.")


def coupling_matrix(h, v, kh, kv, budget="edge"):
    h, v = validate_adjacency(h), validate_adjacency(v)
    if h.shape != v.shape or not np.isfinite([kh, kv]).all():
        raise ValueError("Channel shapes must match and couplings must be finite.")
    if budget == "total":
        # Each coefficient is a total UNDIRECTED edge-weight budget for its channel.
        h = h / (h.sum() / 2) if h.sum() else h
        v = v / (v.sum() / 2) if v.sum() else v
    elif budget != "edge":
        raise ValueError("Budget must be edge or total.")
    return kh * h + kv * v


def laplacian(a):
    a = np.asarray(a, dtype=float)
    return np.diag(a.sum(axis=1)) - a


def spectrum(a):
    return np.linalg.eigvalsh(laplacian(validate_adjacency(a)))
