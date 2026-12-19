"""Compile curated corpora into semantic spatial environments."""

from dataclasses import dataclass

from morphogenesis.spatial.semantic_entities import (
    SemanticEntity,
    SemanticRelation,
)

from morphogenesis.spatial.semantic_registry import (
    SemanticRegistry,
)

from morphogenesis.spatial.semantic_bindings import (
    SpatialBinding,
    SpatialBindings,
)

from morphogenesis.spatial.semantic_manifest import (
    SemanticManifest,
)

from morphogenesis.spatial.semantic_analysis import (
    analyze_semantic_coverage,
)

from .allocation import (
    AllocationPolicy,
    predict_allocation,
    allocate_corpus,
)

from .organization import organize_corpus
from .wings import MAX_WING_ROOMS, organize_wings, wing_policy
from .cartography import analyze_cartography
from .records import CorpusError


@dataclass
class CompiledCorpus:
    graph: object
    semantics: SemanticManifest
    allocations: tuple
    prediction: dict
    document_identifiers: dict
    cartography: dict | None = None
    wing_plan: dict | None = None

    def manifest(self):
        return {
            **({"cartography": self.cartography}
               if self.cartography is not None else {}),
            **({"wing_plan": self.wing_plan} if self.wing_plan is not None else {}),
            "prediction": self.prediction,
            "graph": self.graph.manifest(),
            "allocations": [
                allocation.manifest()
                for allocation in self.allocations
            ],
            "semantics": self.semantics.manifest(),
            "coverage": analyze_semantic_coverage(
                self.semantics
            ),
        }


def compile_corpus(
    index,
    namespace="corpus",
    policy=None,
    semantic_order=False,
    lexical_order=False,
    layout="tree",
):
    if layout not in ("tree", "wings"):
        raise CorpusError("Unknown corpus layout")

    if policy is None:
        policy = wing_policy() if layout == "wings" else AllocationPolicy()

    prediction = predict_allocation(index, policy)

    if layout == "wings":
        wing_policy(policy.documents_per_room, policy.documents_per_shelf)
        if prediction["shelves"] > 128:
            raise CorpusError("Predicted total wing shelf budget exceeded")
        galleries = (prediction["collections"] + 1) // 2
        prediction["galleries"] = galleries
        prediction["rooms"] += galleries
        if prediction["rooms"] > min(MAX_WING_ROOMS, policy.max_rooms):
            raise CorpusError("Predicted total wing room budget exceeded")

    # Preserve compatibility with the default limits
    # of SemanticManifest.from_json.
    entity_count = (
        prediction["documents"]
        + prediction["collections"]
    )

    relation_count = prediction["documents"] + sum(
        len(record.references)
        for record in index.records
    ) - len(index.unresolved_references)

    binding_count = (
        prediction["documents"]
        + prediction["collections"]
        + prediction["collection_rooms"]
    )

    if entity_count > 10000:
        raise CorpusError(
            "Compiled semantic entity budget exceeded"
        )

    if relation_count > 50000:
        raise CorpusError(
            "Compiled semantic relation budget exceeded"
        )

    if binding_count > 50000:
        raise CorpusError(
            "Compiled semantic binding budget exceeded"
        )

    allocations = allocate_corpus(index, policy)
    cartography = None
    ordered = allocations
    wing_plan = None

    if layout == "wings":
        graph, wing_plan, cartography = organize_wings(
            index, allocations, semantic_order=semantic_order, lexical_order=lexical_order,
        )

    elif semantic_order or lexical_order:
        cartography = analyze_cartography(
            index, allocations, lexical_order=lexical_order,
        )

        by_name = {
            room.name: room
            for room in allocations
        }

        ordered = tuple(
            by_name[name]
            for name in cartography["room_order"]
        )

    if layout == "tree":
        graph = organize_corpus(ordered)

    registry = SemanticRegistry()

    document_ids = {}
    collection_ids = {}

    for collection in index.collections():
        entity = SemanticEntity.from_source(
            namespace + ".collection",
            collection,
            collection,
            "collection",
            categories=(collection,),
        )

        collection_ids[collection] = registry.add(
            entity
        )

    for record in index.records:
        entity = SemanticEntity.from_source(
            namespace + ".document",
            record.key,
            record.title,
            record.kind,
            source=record.source,
            description=record.abstract,
            categories=(
                record.collection,
                *record.categories,
            ),
            tags=record.tags,
        )

        document_ids[record.key] = registry.add(
            entity
        )

    for record in index.records:
        identifier = document_ids[record.key]

        registry.add_relation(SemanticRelation(
            collection_ids[record.collection],
            identifier,
            "contains",
        ))

        for target in record.references:
            if target in document_ids:
                registry.add_relation(SemanticRelation(
                    identifier,
                    document_ids[target],
                    "references",
                ))

    bindings = SpatialBindings(
        registry,
        graph.nodes,
        furnishings={
            allocation.name: tuple(
                shelf_name
                for shelf_name, _ in allocation.shelves
            )
            for allocation in allocations
        },
    )

    for collection, identifier in collection_ids.items():
        bindings.add(SpatialBinding(
            identifier,
            "entrance",
            role="index",
        ))

    for allocation in allocations:
        bindings.add(SpatialBinding(
            collection_ids[allocation.collection],
            allocation.name,
            role="collection",
        ))

        for shelf_name, keys in allocation.shelves:
            for key in keys:
                bindings.add(SpatialBinding(
                    document_ids[key],
                    allocation.name,
                    furnishing=shelf_name,
                    role="document",
                ))

    semantics = SemanticManifest(registry, bindings)

    return CompiledCorpus(
        graph=graph,
        semantics=semantics,
        allocations=allocations,
        prediction=prediction,
        document_identifiers=document_ids,
        cartography=cartography,
        wing_plan=wing_plan,
    )
