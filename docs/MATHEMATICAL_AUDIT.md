# Mathematical notes

## The model

Each dancer $i$ has a phase $\theta_i$ in radians: their position in the movement cycle.
It is not a joint angle or a reconstructed pose. Phases are unwrapped, so they keep
growing instead of returning to zero after each cycle. The equation is

$$
\dot\theta_i=\omega_i+\sum_{j}\left(K_hH_{ij}+K_vV_{ij}\right)\sin(\theta_j-\theta_i)+F_iD_i(t,\theta_i).
$$

| Symbol | Meaning |
| --- | --- |
| $\omega_i$ | Natural pace of dancer $i$ |
| $H,\ V$ | Networks of held hands and of who watches whom |
| $K_h,\ K_v$ | Strength of the pull through touch and through sight |
| $F_i$ | Strength of the music's pull on dancer $i$ |
| $D_i$ | How the music acts, described below |

Time is in seconds, and $\omega$, $K$ and $F$ are in $\mathrm{s}^{-1}$. Positive $K$ pulls
dancers together. Some texts write the coupling with a leading minus sign; with the phase
difference in this order, that would make positive $K$ push them apart. The code accepts
negative $K$, but the app's controls do not.

## Networks

$H$ and $V$ are symmetric, with nonnegative weights and zeros on the diagonal. A pair linked
by both touch and sight is counted once in each. Pulls are not divided by a dancer's number
of neighbours.

With a fixed total strength, each network that has links is divided by its total weight,
$\tfrac12\sum_{i,j}H_{ij}$ or $\tfrac12\sum_{i,j}V_{ij}$. So $K_h$ and $K_v$ are separate
budgets. If a network has no links, its budget is unused and is not given to the other.

## Music

The musical phase is $\phi_m(t)=2\pi t/T+\phi_0$, where $T$ is the length of one musical
cycle. There are two different models of its effect.

**Steady pull:**

$$
D_i=\sin(\phi_m-\theta_i).
$$

**Accented beats:**

$$
D_i=-g(t)\sin\theta_i,
$$

$$
g(t)\propto\sum_a s_a\exp\left(\frac{\cos(\phi_m-2\pi c_a)-1}{(2\pi w)^2}\right).
$$

Here $s_a$ is the strength of accent $a$, $w$ is its width as a share of the cycle, and
$c_a$ is its position: the lengths of the beat groups before it, added up and divided by the
length of the whole cycle. For 2+2+3, the positions are $0$, $2/7$ and $4/7$.

By default, $g$ is scaled so that the average of $g^2$ over one cycle is 1, computed with 8192
points. This allows a fair comparison of accent patterns with equal overall accent power. It does not
make the actual effect on the dancers equal, and it does not make the accented model equivalent
to the steady one.

## Near synchrony

Suppose all natural paces are equal and there is no music. Small deviations $\eta$ from
synchrony then follow

$$
\dot\eta=-L\eta,
$$

where $L$ is the Laplacian of the weighted network. Each of its modes fades as
$e^{-\lambda_k t}$, where $\lambda_k$ is an eigenvalue of $L$.

- The mode in which everyone shifts together has $\lambda_1=0$ and does not fade.
- If the network is connected and its weights are positive, then $\lambda_2>0$, so all
  differences fade.
- Separate pairs have one such neutral mode each, so nothing brings the pairs together.

This holds only near synchrony with positive coupling. It does not say that every starting
position leads to synchrony; a circle can also settle into a wave.

## Two exact solutions

**Two dancers** with the same natural pace, one link and difference
$\delta=\theta_2-\theta_1$:

$$
\dot\delta=-2K\sin\delta,\qquad
\tan\frac{\delta(t)}{2}=\tan\frac{\delta(0)}{2}\,e^{-2Kt}.
$$

**One dancer with steady music** of pace $\Omega=2\pi/T$ and difference
$\psi=\theta-\phi_m$:

$$
\dot\psi=\omega-\Omega-F\sin\psi.
$$

The dancer can lock stably to the music when $|\omega-\Omega|<F$.

## Leading a circle

In "Join the circle", dancer $0$ is the visitor, who keeps the pace $\Omega$ and is not
affected by the others. The other $m=N-1$ dancers share the natural pace $\omega$. For
$i=1,\dots,m$, with $\theta_{m+1}=\theta_0$,

$$
\dot\theta_i=\omega+K\sin(\theta_{i-1}-\theta_i)+K\sin(\theta_{i+1}-\theta_i).
$$

Let $g_i=K\sin(\theta_{i+1}-\theta_i)$ for $i=0,\dots,m$.

**A limit.** If everyone keeps the visitor's pace, then $g_i-g_{i-1}=\Omega-\omega$ for each
$i$. Adding these up gives $m(\Omega-\omega)=g_m-g_0$. Since $|g_i|\le K$,

$$
|\Omega-\omega|\le\frac{2K}{m}.
$$

**Below the limit, following is possible.** If the inequality is strict, take

$$
g_i=\left(i-\frac m2\right)(\Omega-\omega),\qquad
\theta_{i+1}-\theta_i=\arcsin\frac{g_i}{K}.
$$

These gaps are antisymmetric, so they add up to zero around the circle, as they must. Every
gap lies strictly between $-\pi/2$ and $\pi/2$. The Laplacian with the visitor held fixed is
therefore positive definite, and the state is stable.

This is a local result: some starting positions lead to a wave instead. In the app, a
visitor's phase is estimated between taps, so the limit is exact only for a perfectly steady
leader.

## Numerical method

- Simulations use the DOP853 method (`solve_ivp`) with relative tolerance $10^{-8}$ and
  absolute tolerance $10^{-10}$ by default. Steps are at most $0.25$ s, and also at most
  $Tw/3$, so that narrow accents are not missed.
- Results are saved at least as often as the requested interval.
- A stumble splits the calculation exactly at its time. The saved value at that moment is the
  one just after the stumble.
- "Join the circle" and the game run in the browser, using Heun's method with steps of at
  most 5 ms.

The tests in `tests/test_engine.py` and `tests/test_player.py` check these results; see
[Validation](https://github.com/simjiahui/folk-dance-synchronization-lab/blob/main/docs/VALIDATION.md).
