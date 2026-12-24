# Research context and limits

This is an abstract oscillator model, not a fitted model of human dance. It uses no
human data and claims no new empirical result.

## Human dance studies

### Folk dancers in a circle

Chauvigné, L. A. S., Walton, A., Richardson, M. J., & Brown, S. (2019).
Multi-person and multisensory synchronization during group dancing.
*Human Movement Science*, 63, 199–208.
[doi:10.1016/j.humov.2018.12.005](https://doi.org/10.1016/j.humov.2018.12.005)

Thirteen expert folk dancers were recorded with 3D motion capture while dancing to
music, holding hands in a circle and seeing one another. Removing any one of
touch, sight or music reduced group synchrony. Touch had the strongest effect on
horizontal movement and also affected vertical movement.

An earlier version of the study is Chapter 4 of Chauvigné's
[2017 PhD thesis](https://macsphere.mcmaster.ca/bitstream/11375/22663/2/Chauvigne_Lea_201711_PhD.pdf)
(McMaster University). It adds detail relevant here:

- The two dances were Greek, one in 7/8 and one in 4/4, with a leader in the centre.
- Vertical stepping depended most on music and showed no significant effect of vision.
- Synchrony was higher between neighbours and fell with distance around the circle.

*Sources read: the abstract of the published article and the full thesis chapter. The
journal's full text was not available, and its analysis may differ from the thesis.*

### Pairs dancing to music

Bigand, F., Bianco, R., Abalde, S. F., & Novembre, G. (2024). The geometry of
interpersonal synchrony in human dance. *Current Biology*, 34(13), 3011–3019.e4.
[doi:10.1016/j.cub.2024.05.055](https://doi.org/10.1016/j.cub.2024.05.055)
(open access; full text read)

Pairs without dance training danced freely, hearing the same or different music and
either seeing each other or not; 35 pairs were analysed. Music and visual contact each
increased synchrony, with no evidence of an interaction, but mostly through different
movements: front-to-back for music, sideways and hand movements for the partner.
Vertical bounce responded to both.

### Oscillator models of human groups

- Alderisio, F., Fiore, G., Salesse, R. N., Bardy, B. G., & di Bernardo, M. (2017).
  Interaction patterns and individual dynamics shape the way we move in synchrony.
  *Scientific Reports*, 7, 6846.
  [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC5533803/). Two groups of seven people
  coordinated hand movements while seeing everyone, two neighbours in a ring, a line, or
  one central person. Coordination depended on this pattern and on how similar the
  individuals were. Networks of oscillators captured the results well.
- Shahal, S., et al. (2020). Synchronization of complex human networks. *Nature
  Communications*, 11. [doi:10.1038/s41467-020-17540-7](https://doi.org/10.1038/s41467-020-17540-7).
  Violinists heard each other through controlled links and delays. Players changed their
  tempo and ignored conflicting signals, which the basic Kuramoto model does not include.
- Shniderman, E., et al. (2024). How synchronized human networks escape local minima. *Nature
  Communications*, 15, 9298.
  [doi:10.1038/s41467-024-53540-7](https://doi.org/10.1038/s41467-024-53540-7). Violinists
  linked in a one-way ring moved from playing together into waves as the delay between
  them was increased. The waves in this app arise without delays, from the starting positions.

### What this means for the model

| Model choice | Relation to these studies |
| --- | --- |
| Separate touch, sight and music terms | Matches the channels manipulated in the 2019 study |
| Contact in a circle | Matches its formation; the model has no central leader |
| Terms simply added together | The 2024 study found no interaction between music and vision, but across different movements. That does not show that inputs add within one phase |
| One phase per dancer | Cannot represent the finding of both studies that the effects depend on movement direction |
| Default coupling strengths | Chosen for illustration, not estimated from either study |

Comparing the model with the 2019 conditions, by removing one channel at a time, would
be a natural next step. It has not been done, and qualitative agreement would not by
itself validate the model.

## Mathematical background

- Coupled phase oscillators on networks: Arenas, A., Díaz-Guilera, A., Kurths, J.,
  Moreno, Y., & Zhou, C. (2008). Synchronization in complex networks. *Physics
  Reports*, 469, 93–153.
  [doi:10.1016/j.physrep.2008.09.002](https://doi.org/10.1016/j.physrep.2008.09.002)
- The onset of synchrony with infinitely many oscillators: Chiba, H. (2015). A proof of the
  Kuramoto conjecture for a bifurcation structure of the infinite-dimensional Kuramoto
  model. *Ergodic Theory and Dynamical Systems*, 35(3), 762–834.
  [doi:10.1017/etds.2013.68](https://doi.org/10.1017/etds.2013.68). That setting has
  everyone linked to everyone; the small networks here are different.
- The same model in engineering, including power networks, vehicle coordination and clock
  synchronization: Dörfler, F., & Bullo, F. (2014). Synchronization in complex networks
  of phase oscillators: A survey. *Automatica*, 50, 1539–1564.
  [doi:10.1016/j.automatica.2014.04.012](https://doi.org/10.1016/j.automatica.2014.04.012)
- One leader driving others on rings and chains: Radicchi, F., & Meyer-Ortmanns, H. (2006).
  Entrainment of coupled oscillators on regular networks by pacemakers. *Physical Review
  E*, 73, 036218. [arXiv:cond-mat/0603346](https://arxiv.org/abs/cond-mat/0603346)
- Waves (twisted states) on rings and how often they occur: Wiley, D. A., Strogatz,
  S. H., & Girvan, M. (2006). The size of the sync basin. *Chaos*, 16, 015103; and
  Delabays, R., Tyloo, M., & Jacquod, P. (2017). The size of the sync basin revisited.
  *Chaos*, 27, 103109. [doi:10.1063/1.4986156](https://doi.org/10.1063/1.4986156)
- Reservoir forecasting: Pathak, J., Hunt, B., Girvan, M., Lu, Z., & Ott, E. (2018).
  Model-free prediction of large spatiotemporally chaotic systems from data: A
  reservoir computing approach. *Physical Review Letters*, 120, 024102.
  [doi:10.1103/PhysRevLett.120.024102](https://doi.org/10.1103/PhysRevLett.120.024102)

These are background references. The specific results used here are derived in the
mathematical notes and checked by the tests.

## Limits

- No biomechanics, choreography, reaction delays, changing attention or random noise.
- Links between dancers are equally strong in both directions. A newcomer copying a senior
  dancer would be better described by a one-way or unequal link.
- Visual links are prescribed, not derived from where dancers stand or look.
- The response to musical accents is an assumed curve, not a measured one. The
  2+2+3, 2+3+2 and 3+2+2 patterns are onset groupings, not named dances.
- A high locking score in a finite run does not prove permanent locking.
- Stability predictions hold only near synchrony, for identical natural frequencies,
  no music and positive symmetric coupling.
- Forecasts are tested within single simulated runs, not on new dancers.
