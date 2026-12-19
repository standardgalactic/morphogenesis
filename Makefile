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
