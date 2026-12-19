"""Predictive allocation of curated corpus collections."""

from dataclasses import dataclass, asdict
from hashlib import sha256

from .records import CorpusError


def collection_identifier(name):
    return sha256(
        name.encode("utf-8")
    ).hexdigest()[:20]


def ceiling_division(a, b):
    return (a + b - 1) // b


@dataclass(frozen=True)
class AllocationPolicy:
    documents_per_room: int = 200
    documents_per_shelf: int = 20
    max_rooms: int = 128
    max_shelves: int = 2048

    def __post_init__(self):
        for value in (
            self.documents_per_room,
            self.documents_per_shelf,
            self.max_rooms,
            self.max_shelves,
        ):
            if type(value) is not int or value < 1:
                raise CorpusError(
                    "Allocation limits must be positive"
                )


@dataclass(frozen=True)
class RoomAllocation:
    name: str
    collection: str
    document_keys: tuple
    shelves: tuple

    def manifest(self):
        return asdict(self)


def predict_allocation(index, policy):
    groups = index.collections()

    rooms = 1
    shelves = 0

    for records in groups.values():
        count = len(records)

        full, remainder = divmod(
            count, policy.documents_per_room
        )

        rooms += full + int(remainder > 0)

        shelves += full * ceiling_division(
            policy.documents_per_room,
            policy.documents_per_shelf,
        )

        shelves += ceiling_division(
            remainder,
            policy.documents_per_shelf,
        )

    if rooms > policy.max_rooms:
        raise CorpusError(
            f"Predicted rooms {rooms} exceed "
            f"budget {policy.max_rooms}"
        )

    if shelves > policy.max_shelves:
        raise CorpusError(
            f"Predicted shelves {shelves} exceed "
            f"budget {policy.max_shelves}"
        )

    return {
        "documents": len(index.records),
        "collections": len(groups),
        "rooms": rooms,
        "collection_rooms": rooms - 1,
        "shelves": shelves,
    }


def allocate_corpus(index, policy):
    prediction = predict_allocation(index, policy)

    allocations = []
    used_names = set()

    for collection, records in index.collections().items():
        identifier = collection_identifier(collection)

        keys = tuple(
            record.key for record in records
        )

        for offset in range(
            0, len(keys), policy.documents_per_room
        ):
            room_keys = keys[
                offset:offset + policy.documents_per_room
            ]

            number = (
                offset // policy.documents_per_room + 1
            )

            name = f"collection_{identifier}_{number:04d}"

            if name in used_names:
                raise CorpusError(
                    "Spatial identifier collision"
                )

            used_names.add(name)

            shelves = []

            for start in range(
                0,
                len(room_keys),
                policy.documents_per_shelf,
            ):
                shelf_number = (
                    start // policy.documents_per_shelf + 1
                )

                shelves.append((
                    f"shelf_{shelf_number:04d}",
                    room_keys[
                        start:
                        start + policy.documents_per_shelf
                    ],
                ))

            allocations.append(RoomAllocation(
                name=name,
                collection=collection,
                document_keys=room_keys,
                shelves=tuple(shelves),
            ))

    if len(allocations) + 1 != prediction["rooms"]:
        raise RuntimeError(
            "Allocation prediction mismatch"
        )

    if sum(
        len(room.shelves) for room in allocations
    ) != prediction["shelves"]:
        raise RuntimeError(
            "Shelf prediction mismatch"
        )

    return tuple(allocations)
