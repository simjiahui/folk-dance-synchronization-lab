# Stage 1 mathematical implementation audit

The state theta is an unwrapped movement-cycle phase (radians), not a joint angle
or reconstructed dance pose. Time is in seconds; omega, K and F have units s^-1.
The implemented equation is

    theta'_i = omega_i + sum_j (K_h H_ij + K_v V_ij) sin(theta_j-theta_i) + F_i D_i.

Positive K is attractive. The request's leading minus signs would instead make
positive K repulsive with its stated phase-difference order. Signed K is supported
by the engine; the public controls use nonnegative K. This is a disclosed modeling
convention, not an algebraic equivalence to the negative-sign equation.

H and V are symmetric, nonnegative, zero-diagonal weighted adjacency matrices.
Edges in both channels contribute twice, once per channel. There is no degree
normalization. Under the fixed-total budget, each nonempty channel is divided by
its total undirected weight (sum/2), so K_h and K_v are separate channel budgets.
Empty channels contribute zero; their unused budgets are not redistributed.

Phase entrainment has D_i=sin(phi_m-theta_i), phi_m=2pi*t/T+phi_0.
Structured accents have D_i=g(t)Z(theta_i), Z=-sin(theta_i). They are different
models. g is a positive sum of circular von Mises bumps:
exp(kappa*(cos(phi_m-2pi*c_a)-1)), kappa=(2pi*width)^-2.
Onsets c_a are cumulative group lengths / sum(group lengths). Normalization sets
cycle-average g^2=1 via 8192-point periodic quadrature. Thus equal RMS comparisons
of accent patterns hold envelope energy fixed, not delivered oscillator work.
The sine entrainment drive has a state-dependent power and is not declared
energy-equivalent to the accent family.

DOP853 solve_ivp uses rtol=1e-8, atol=1e-10 by default; max_step is bounded by
min(0.25,T*width/3). Output intervals are at most the requested dt. An instantaneous
kick splits integration exactly at its time; the event sample is post-kick.

For identical frequencies and unforced symmetric coupling, in a rotating frame
near synchrony eta'=-L_A eta. Each eigenmode decays exp(-lambda_k*t).
The zero mode is neutral; connected positive-weight graphs have lambda_2>0.
Disconnected pairs have multiple neutral component modes and no global recovery
prediction. Negative coupling or phase differences far from zero invalidate the
positive-Laplacian stability interpretation. No global convergence claim is made.

For two identical oscillators with one edge K, delta'= -2K sin(delta), and
 tan(delta(t)/2)=tan(delta(0)/2) exp(-2Kt) on a continuous branch.
For one music-forced oscillator psi=theta-phi_m satisfies
 psi'=omega-Omega-F*sin(psi). Stable 1:1 locking exists for |omega-Omega|<F.

Analytical verification is implemented in tests/test_engine.py. Executed outcomes
are recorded separately in docs/VALIDATION.md after running the suite.
