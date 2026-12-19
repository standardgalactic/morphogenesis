.RECIPEPREFIX := >

.PHONY: help diagnostics torus test clean

help:
> @echo "Morphogenesis experimental environment"
> @echo "  make diagnostics  Inspect Blender environment"
> @echo "  make torus        Generate procedural torus"
> @echo "  make test         Run mathematical tests"
> @echo "  make clean        Remove generated artifacts"

diagnostics:
> ./scripts/blender-run scripts/diagnostics.py

torus:
> ./scripts/blender-run experiments/geometry/torus.py

test:
> python3 -m unittest discover -s tests -v

clean:
> find assets renders manifests -type f ! -name .gitkeep -delete

.PHONY: surfaces

surfaces:
> ./scripts/blender-run experiments/geometry/surface_catalogue.py

.PHONY: topology

topology:
> python3 experiments/geometry/topological_catalogue.py

.PHONY: differential convergence

differential:
> python3 experiments/geometry/differential_catalogue.py

convergence:
> python3 experiments/geometry/convergence.py

MATH_PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: asymptotics willmore landscape

asymptotics:
> $(MATH_PYTHON) experiments/geometry/spherical_asymptotics.py

willmore:
> python3 experiments/geometry/willmore_minimization.py

landscape:
> python3 experiments/geometry/willmore_landscape.py

.PHONY: willmore-convergence

willmore-convergence:
> python3 experiments/geometry/willmore_convergence.py

.PHONY: sphere-flow

sphere-flow:
> python3 experiments/geometry/sphere_flow.py

.PHONY: construction-test architecture

construction-test:
> timeout 10s python3 -m unittest discover -s tests -p 'test_construction.py' -v

architecture:
> timeout 30s ./scripts/blender-run experiments/architecture/catalogue.py

.PHONY: realization

realization:
>timeout -k 1s 5s python3 experiments/spatial/realization_catalogue.py

.PHONY: cyclic

cyclic:
>timeout -k 1s 5s python3 experiments/architecture/cyclic_catalogue.py

.PHONY: routing

routing:
>timeout -k 1s 5s python3 experiments/spatial/routing_catalogue.py

.PHONY: consolidation

consolidation:
>timeout -k 1s 5s python3 experiments/architecture/consolidation_catalogue.py

.PHONY: navigation

navigation:
>timeout -k 1s 5s python3 experiments/spatial/navigation_catalogue.py

.PHONY: grammars

grammars:
>timeout -k 1s 5s python3 experiments/spatial/grammar_catalogue.py

.PHONY: furnishings

furnishings:
>timeout -k 1s 5s python3 experiments/architecture/furnishing_catalogue.py

.PHONY: semantics

semantics:
>timeout -k 1s 5s python3 experiments/spatial/semantic_catalogue.py

.PHONY: corpus

corpus:
>timeout -k 1s 5s python3 experiments/corpus/catalogue.py
