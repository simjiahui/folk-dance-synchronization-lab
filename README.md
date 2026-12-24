# Folk Dance Synchronization Lab

**The mathematics of moving together.** An interactive mathematical model, inspired by
folk dance, of how touch, sight and music can bring a group into step.

**[Try the app](https://folk-dance-synchronization-lab.streamlit.app/)** (it may take a moment to wake up)

[![The app: eight simulated dancers in a circle, with their synchrony over time](docs/screenshots/dance-floor.png)](https://folk-dance-synchronization-lab.streamlit.app/)

Each dancer is a point moving through a repeating cycle. Dancers pull each other into
step through contact and visual links, while music pulls on everyone. The app lets you
change the formation, coupling and rhythm, and see what happens.

This is an abstract model. It uses no recordings of people and has not been validated
against human dance.

## What you can explore

| Page | |
| --- | --- |
| **Dance Floor** | Play a simulation and export its data |
| **Rhythm and Entrainment** | Compare steady musical pull with 2+2+3-style accents |
| **Synchronization Analysis** | Measure group synchrony and recovery from a disturbance |
| **Network Experiment Studio** | Compare lines, circles and pairs over many random starts |
| **Forecasting and Mathematical Background** | Test forecasting methods against simple baselines; read the theory |

## Findings within the model

- A closed circle usually synchronizes better than an open line: in 56 of 60 random
  starts at equal strength per link (0.8), but only 39 of 60 at equal total strength.
- Once dancers lock to the music, continuing at the known tempo predicts their movement
  better than the machine-learning forecasters tested here.

See [the full results](docs/DEMONSTRATIONS.md), with ranges across seeds.

## Run it

Requires Python 3.12.

```sh
python3.12 -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -e .
streamlit run app.py
```

The simulation package also works without the app:

```python
import numpy as np
from folk_dance_lab.metrics import order_parameter
from folk_dance_lab.model import Simulation, simulate
from folk_dance_lab.networks import contact_graph, visual_graph

n = 8
run = simulate(Simulation(
    h=contact_graph(n, "cycle"), v=visual_graph(n, "none"),
    omega=np.full(n, 2 * np.pi / 4), theta0=np.linspace(-0.8, 0.8, n),
))
print(order_parameter(run.theta)[-1])  # 1 means perfect synchrony
```

## The model

$$
\dot\theta_i=\omega_i+\sum_j(K_hH_{ij}+K_vV_{ij})\sin(\theta_j-\theta_i)+F_iD_i(t,\theta_i)
$$

Here $\theta_i$ is a dancer's position in the movement cycle, $\omega_i$ their natural
pace, $H$ and $V$ the contact and visual networks, and $D_i$ the influence of music.

## Documentation

- [Results](docs/DEMONSTRATIONS.md) and how to reproduce them
- [Research context and limits](docs/RESEARCH.md), including the dance studies behind it
- [Mathematical notes](docs/MATHEMATICAL_AUDIT.md)
- [Validation](docs/VALIDATION.md) and tests (`pip install -e '.[dev]'`, then `pytest`)
- [Deployment](docs/DEPLOYMENT.md)

## Citation and license

By Sim Jia Hui. To cite the software, see [CITATION.cff](CITATION.cff).
Code is under the [MIT license](LICENSE); see [attribution](docs/ATTRIBUTION.md) for
dependencies.
