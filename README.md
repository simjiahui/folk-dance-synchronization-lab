# Folk Dance Synchronization Lab

How do dancers fall into step without a leader? This is a small interactive simulation,
inspired by folk dance, of how touch, sight and music can bring a group together. You
can watch it, hear it and change it.

**[Try the app](https://folk-dance-synchronization-lab.streamlit.app/)** (it may take a moment to wake up)

[![The app: eight simulated dancers holding hands in a circle, with their stamps and togetherness over time](docs/screenshots/dance-floor.png)](https://folk-dance-synchronization-lab.streamlit.app/)

Each dancer repeats one simple movement that ends in a stamp. Dancers adjust to the
people they hold hands with or watch, and music pulls on everyone.

This is an abstract model. It uses no recordings of people and has not been validated
against human dance.

## Where the idea came from

I started folk dancing in the spring of 2024. In many of our dances, from Bulgaria, Turkey,
Romania, Hungary and elsewhere, we hold hands, link pinkies or even hold each other's belts.
New members tend to copy a senior dancer next to them, which reminded me of the coupled
oscillators in the Kuramoto model. At the time I was doing my master's under Prof. Hayato
Chiba, who [proved the Kuramoto conjecture](https://doi.org/10.1017/etds.2013.68) about how
synchrony appears in infinitely large groups of oscillators.

## Why is this interesting?

**Agreeing with your neighbours is not the same as agreeing as a group.** Of 300 simulated
circles that started at random, 54 got stuck: every dancer stayed fairly close to their two
neighbours, but the circle as a whole never came together. With shared music, none got stuck.

The same kind of equation is used to study power networks, coordinated vehicles and
synchronized clocks. A dance circle makes it easy to picture: who is connected to whom, how
strongly, and whether there is a shared signal.

## What is in the app

| Page | |
| --- | --- |
| **Start here** | Five short scenes, with sound, and why they matter |
| **Join the circle** | Become one of the dancers by tapping along, or try to lead the others |
| **Game: lead the dance** | Only you hear the music. Keep seven dancers in step through your two hands |
| **Make your own dance** | Choose the dancers, formation and music; download the data |
| **Following the music** | See who locks on to the beat, and who lands early or late |
| **Staying in step** | Compare neighbours with the whole group; recover from a stumble |
| **Lines, circles and pairs** | Compare formations over many random groups |
| **Predicting the dance** | Test whether the rest of a dance can be predicted |
| **The maths, step by step** | Build the equation up from a single dancer |

The tune was made up for this app and is played by the browser. It is not real folk or
Balkan music; the app links to recordings of the real thing.

## Findings within the model

- A circle holding hands can get stuck in a travelling wave (54 of 300 random starts). An
  open line cannot, and shared music removed the problem in all 300.
- When dancers start fairly close together, a circle usually gets into step better than an
  open line: in 56 of 60 groups at equal strength per link (0.8), but only 39 of 60 at equal
  total strength.
- One steady leader in a circle of N identical dancers can pull the others along only if the
  difference in pace is below 2K/(N − 1): the larger the circle, the gentler the lead.
- Once dancers lock to the music, simply keeping the beat predicts their movement better
  than the machine-learning methods tested here.

See [the full results](docs/DEMONSTRATIONS.md), with ranges across random starts.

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
