# Numerical results

Run `python examples/reproduce.py --output outputs/demo` to regenerate everything
here. The full output is in [demo-results.json](demo-results.json). All results
describe this model at these settings, not human dancers.

## Which formation synchronizes best?

Eight dancers, no music, no visual links, 18 s. Each of 60 seeds (0–59) draws new
natural frequencies and starting phases, shared by all formations. The table shows
the mean of R over the last 30 samples (0.1 s apart), with the 5th–95th percentile
of seeds. R = 1 is perfect synchrony.

| Coupling | Path (open line) | Cycle (closed circle) | Pairs | Cycle above path |
| --- | --- | --- | --- | --- |
| 0.2 per edge | 0.891 (0.655–0.988) | 0.949 (0.858–0.995) | 0.676 (0.352–0.958) | 52 of 60 |
| 0.8 per edge | 0.976 (0.916–0.999) | 0.996 (0.989–1.000) | 0.683 (0.352–0.964) | 56 of 60 |
| 1.6 per edge | 0.993 (0.974–1.000) | 0.999 (0.997–1.000) | 0.683 (0.353–0.964) | 57 of 60 |
| 0.2 in total | 0.603 (0.233–0.917) | 0.606 (0.220–0.910) | 0.581 (0.235–0.892) | 24 of 60 |
| 0.8 in total | 0.832 (0.526–0.975) | 0.868 (0.659–0.980) | 0.676 (0.352–0.958) | 39 of 60 |
| 1.6 in total | 0.903 (0.681–0.991) | 0.949 (0.858–0.995) | 0.681 (0.352–0.964) | 46 of 60 |

- At equal strength per edge, the circle beats the open line in most seeds. It also
  has one more edge, hence more total coupling.
- At equal *total* coupling the advantage is smaller, and at the weakest value there
  is none. Individual seeds often reverse the order, so a single run cannot settle
  the comparison.
- Separate pairs are not connected to each other, so contact cannot bring the whole
  group together. Their R mostly reflects the starting phases and frequencies.
- These are values after 18 s. With weak coupling the group is still settling.

## Can a circle get stuck?

Eight dancers holding hands (K = 1 per edge), with phases drawn from the whole cycle and
natural frequencies 2π/2.1 + N(0, 0.2²) rad/s, simulated for 40 s with seeds 0–299. A
circle counts as stuck when the phase differences around it add up to a nonzero number
of full turns at the end.

| Condition | Stuck in a wave | R above 0.9 at the end | Median R |
| --- | --- | --- | --- |
| Circle | 54 of 300 | 245 of 300 | 0.981 |
| Circle with music (T = 2 s, F = 0.8) | 0 of 300 | 300 of 300 | 0.997 |
| Open line | not possible | 179 of 300 | 0.933 |

- R is averaged over the last 3 s.
- In a stuck circle, neighbours are about an eighth of a cycle apart, so they are fairly
  close to each other while the group as a whole is not in step. These are the known
  *twisted states* of oscillators on a ring; see [research context](RESEARCH.md).
- The open line has no loop and so no such wave, but it settles more slowly and its two
  ends can stay further apart.
- The comparison of formations above starts all phases within ±1 rad, where this does
  not arise. The proportion that gets stuck depends on these settings and on group size.

## Can a model forecast the movement?

Eight dancers in a circle, driven by music (T = 4 s, F = 0.4), with dancer 1 kicked
by 1.2 rad at 9.6 s. Models are fitted to the first 80% of the run, sampled every
0.2 s, and must predict the final 20% without further input. Results cover the same
60 seeds; the echo state network (ESN) is refitted with 10 random reservoirs each.

| Method | Phase error in rad: median (minimum–maximum) |
| --- | --- |
| Persistence (repeat the last value) | 1.692 (1.692–1.692) |
| Ridge autoregression | 0.099 (0.031–0.185) |
| Echo state network | 0.085 (0.044–0.217) |
| Music tempo (continue at the known tempo) | 0.002 (0.002–0.003) |

The ESN beats ridge regression in 53.5% of the comparisons, so neither is clearly
better. By the forecast window the dancers are locked to the music, and simply
continuing at the known tempo is far more accurate than either. That baseline is
given the tempo, while the fitted models must learn it. This is an easy forecasting
problem; it is not evidence that these methods could predict real dancers.

## Checks against theory

- **Decay near synchrony:** for a circle of eight with K = 0.8, theory predicts a decay
  rate of 0.46863 per second. The full nonlinear simulation stays within 3×10⁻⁸ rad of
  the prediction for a 0.02 rad disturbance.
- **Recovery example (one run, seed 42):** after the 1.2 rad kick above, relative
  phases return to within 0.1 rad RMS of an unkicked run in 1.0 s. This illustrates
  the tool; it is not a general recovery time.
