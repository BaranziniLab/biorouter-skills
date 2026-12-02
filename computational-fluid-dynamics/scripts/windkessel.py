#!/usr/bin/env python3
"""Three-element Windkessel (RCR) outlet: pressure from a flow history, and a first design.

    P(t) = Pd + Zc * Q(t) + Pc(t),    C * dPc/dt = Q(t) - Pc(t) / Rd

Zc is the proximal (characteristic) resistance, Rd the distal resistance, C the compliance, Pd the
pressure the distal side drains to. Use one consistent unit system; for a 3-D outlet, resistances are
pressure per volumetric flow (for example Pa s / m^3). Q is the flow leaving the model through the
outlet, positive outward.

The update is exact for flow that is constant over each step, so it does not drift with the step size
when the flow history is a staircase; for smooth flow use a step small against Rd*C.

For research modelling only. Parameter values come from measured pressure and flow, or from a published
calibration for the population and conditions studied, never from this file. Nothing here supports a
decision about a patient.
"""
from __future__ import annotations

import math

import numpy as np


def three_element(q, dt: float, zc: float, rd: float, c: float, pc0: float = 0.0, pd: float = 0.0) -> np.ndarray:
    if min(dt, rd, c) <= 0 or zc < 0:
        raise ValueError("dt, Rd and C must be positive and Zc non-negative")
    q = np.asarray(q, dtype=float)
    if not np.all(np.isfinite(q)):
        raise ValueError("flow contains non-finite values")
    e = math.exp(-dt / (rd * c))
    pc = np.empty(len(q))
    pc[0] = pc0
    for i in range(len(q) - 1):
        pc[i + 1] = pc[i] * e + rd * q[i] * (1.0 - e)
    return pd + zc * q + pc


def design(p_mean: float, q_mean: float, zc_fraction: float, tau: float, pd: float = 0.0) -> dict:
    """First estimates: total resistance from mean pressure and flow, split by a chosen proximal share,
    and compliance from a chosen distal time constant tau = Rd * C (diastolic decay)."""
    if q_mean <= 0 or not 0 <= zc_fraction < 1 or tau <= 0 or p_mean <= pd:
        raise ValueError("need positive mean flow, mean pressure above Pd, 0 <= Zc share < 1 and positive tau")
    r_total = (p_mean - pd) / q_mean
    zc = zc_fraction * r_total
    rd = r_total - zc
    return {"R_total": r_total, "Zc": zc, "Rd": rd, "C": tau / rd, "tau": tau,
            "note": "starting values to tune against measured pressure and flow, not calibrated parameters"}
