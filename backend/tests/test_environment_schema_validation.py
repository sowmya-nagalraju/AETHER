
import pytest
from pydantic import ValidationError

from app.schemas.environment import (
    EnvironmentCreate,
    EnvironmentEntityCreate,
    EnvironmentEntityUpdate,
    EnvironmentResourceCreate,
    EnvironmentResourceUpdate,
)
from app.schemas.environment_relationship import (
    EnvironmentRelationshipUpdate,
)


def test_entity_rejects_nan_coordinate():
    with pytest.raises(ValidationError):
        EnvironmentEntityCreate(
            entity_type="zone",
            name="Zone A",
            position_x=float("nan"),
        )


def test_entity_rejects_infinite_coordinate():
    with pytest.raises(ValidationError):
        EnvironmentEntityCreate(
            entity_type="zone",
            name="Zone A",
            position_y=float("inf"),
        )


def test_entity_update_rejects_null_attributes():
    with pytest.raises(ValidationError):
        EnvironmentEntityUpdate(attributes=None)


def test_relationship_update_rejects_empty_update():
    with pytest.raises(ValidationError):
        EnvironmentRelationshipUpdate()


def test_relationship_update_rejects_null_attributes():
    with pytest.raises(ValidationError):
        EnvironmentRelationshipUpdate(attributes=None)


def test_relationship_update_rejects_extra_fields():
    with pytest.raises(ValidationError):
        EnvironmentRelationshipUpdate(
            attributes={},
            unexpected="value",
        )


def test_resource_rejects_excessive_decimal_precision():
    with pytest.raises(ValidationError):
        EnvironmentResourceCreate(
            resource_type="water",
            quantity="123456789012345.12345",
            unit="litres",
        )


def test_resource_update_rejects_null_quantity():
    with pytest.raises(ValidationError):
        EnvironmentResourceUpdate(quantity=None)


def test_environment_rejects_null_configuration():
    with pytest.raises(ValidationError):
        EnvironmentCreate(
            workspace_id=1,
            name="Water System",
            configuration=None,
        )
