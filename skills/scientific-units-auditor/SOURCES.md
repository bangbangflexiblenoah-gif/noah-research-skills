# Sources and scope

[NIST conversion tables](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8), [temperature conventions](https://www.nist.gov/pml/owm/si-units-temperature) and [TN 1297 on propagation](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty). [Chave et al. (2014), Eq. 4 and Table 1](https://stri-sites.si.edu/docs/publications/pdfs/Chave-et-al_2014_GlobChangeBio-new_biomass_equations.pdf#page=9) provides a numerical cross-check of the density conversion. [Kassis et al., Scientific Agent Skills, 2026](https://arxiv.org/abs/2609.00065) informed the review of unit boundaries. The dimension grammar, propagation and reports were implemented independently.

## Design context

The following fixed snapshots motivated checks for density conventions in empirical formulas. They are independent projects. Links identify the inspected versions only.

- [adeltor11/Skill-Inventarios-Forestales-Carbono-CR](https://github.com/adeltor11/Skill-Inventarios-Forestales-Carbono-CR/tree/a907240382a84c9cd1db9f301ef6d19cf7b4b229) at `a907240382a84c9cd1db9f301ef6d19cf7b4b229` (MIT).

Yinuo Huang, 2026. The code, synthetic fixtures, tests and documentation were developed with AI assistance for Noah Research Skills. The JSON runner is bundled separately in each distribution. No external program, dataset, private patch or model weights are bundled. Dependencies retain their own licences. No affiliation or upstream acceptance is claimed.
