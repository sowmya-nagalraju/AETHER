
from decimal import Decimal

from app.simulation.contracts import (
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
)
from app.simulation.rules import (
    allocation_limit,
    order_allocation_candidates,
)


def test_higher_priority_destinations_are_processed_first():
    reservoir = ReservoirInput(
        entity_id=1,
        name="Reservoir",
        available_water=Decimal("500000"),
    )

    zone = DemandInput(
        entity_id=2,
        name="Central Zone",
        entity_type="Zone",
        required_water=Decimal("200000"),
        priority=5,
    )

    hospital = DemandInput(
        entity_id=3,
        name="Central Hospital",
        entity_type="Hospital",
        required_water=Decimal("50000"),
        priority=10,
    )

    connections = (
        SupplyConnectionInput(
            source_entity_id=1,
            target_entity_id=2,
            relationship_type="supplies",
            capacity=Decimal("200000"),
        ),
        SupplyConnectionInput(
            source_entity_id=1,
            target_entity_id=3,
            relationship_type="supplies",
            capacity=Decimal("50000"),
        ),
    )

    ordered = order_allocation_candidates(
        reservoirs=(reservoir,),
        demands=(zone, hospital),
        connections=connections,
    )

    assert [
        candidate.demand.name
        for candidate in ordered
    ] == [
        "Central Hospital",
        "Central Zone",
    ]


def test_equal_priority_destinations_use_entity_id_order():
    reservoir = ReservoirInput(
        entity_id=1,
        name="Reservoir",
        available_water=Decimal("1000"),
    )

    demands = (
        DemandInput(
            entity_id=5,
            name="Zone B",
            entity_type="Zone",
            required_water=Decimal("100"),
            priority=5,
        ),
        DemandInput(
            entity_id=3,
            name="Zone A",
            entity_type="Zone",
            required_water=Decimal("100"),
            priority=5,
        ),
    )

    connections = (
        SupplyConnectionInput(
            source_entity_id=1,
            target_entity_id=5,
            relationship_type="supplies",
            capacity=Decimal("100"),
        ),
        SupplyConnectionInput(
            source_entity_id=1,
            target_entity_id=3,
            relationship_type="supplies",
            capacity=Decimal("100"),
        ),
    )

    ordered = order_allocation_candidates(
        reservoirs=(reservoir,),
        demands=demands,
        connections=connections,
    )

    assert [
        candidate.demand.entity_id
        for candidate in ordered
    ] == [3, 5]


def test_multiple_reservoirs_use_entity_id_order():
    reservoirs = (
        ReservoirInput(
            entity_id=10,
            name="Reservoir B",
            available_water=Decimal("500"),
        ),
        ReservoirInput(
            entity_id=4,
            name="Reservoir A",
            available_water=Decimal("500"),
        ),
    )

    demand = DemandInput(
        entity_id=20,
        name="Central Zone",
        entity_type="Zone",
        required_water=Decimal("500"),
        priority=5,
    )

    connections = (
        SupplyConnectionInput(
            source_entity_id=10,
            target_entity_id=20,
            relationship_type="supplies",
            capacity=Decimal("500"),
        ),
        SupplyConnectionInput(
            source_entity_id=4,
            target_entity_id=20,
            relationship_type="supplies",
            capacity=Decimal("500"),
        ),
    )

    ordered = order_allocation_candidates(
        reservoirs=reservoirs,
        demands=(demand,),
        connections=connections,
    )

    assert [
        candidate.reservoir.entity_id
        for candidate in ordered
    ] == [4, 10]


def test_allocation_limit_respects_supply():
    assert allocation_limit(
        Decimal("100"),
        Decimal("500"),
        Decimal("300"),
    ) == Decimal("100")


def test_allocation_limit_respects_demand():
    assert allocation_limit(
        Decimal("500"),
        Decimal("100"),
        Decimal("300"),
    ) == Decimal("100")


def test_allocation_limit_respects_connection_capacity():
    assert allocation_limit(
        Decimal("500"),
        Decimal("300"),
        Decimal("100"),
    ) == Decimal("100")


def test_allocation_limit_handles_zero_remaining_quantity():
    assert allocation_limit(
        Decimal("0"),
        Decimal("300"),
        Decimal("100"),
    ) == Decimal("0")
