# The comparison operators are what is under test here
# ruff: noqa: PLR0124, SIM201, SIM202
import pytest

from fhirpy import AsyncFHIRClient, SyncFHIRClient

clients = pytest.mark.parametrize(
    "client",
    [SyncFHIRClient("mock"), AsyncFHIRClient("mock")],
    ids=["sync", "async"],
)


@clients
def test_unsaved_resources_are_only_equal_to_themselves(client):
    patient = client.resource("Patient", name=[{"family": "Smith"}])
    observation = client.resource("Observation", status="final")

    assert patient == patient
    assert not patient != patient
    assert patient != observation
    assert not patient == observation
    assert patient != client.resource("Patient", name=[{"family": "Smith"}])


@clients
def test_removing_an_unsaved_resource_removes_that_resource(client):
    first = client.resource("Patient", name=[{"family": "First"}])
    second = client.resource("Patient", name=[{"family": "Second"}])
    patients = [first, second]

    patients.remove(second)

    assert patients[0] is first
    assert second not in patients


@clients
def test_not_equal_is_the_opposite_of_equal(client):
    active = client.resource("Patient", id="1", active=True)
    inactive = client.resource("Patient", id="1", active=False)
    other = client.resource("Patient", id="2", active=True)
    reference = client.reference("Patient", "1")

    for left, right in [(active, inactive), (active, reference), (reference, active)]:
        assert left == right
        assert not left != right

    for left, right in [(active, other), (other, reference), (active, dict(active))]:
        assert left != right
        assert not left == right
