from typing import Literal, get_type_hints
from unittest.mock import patch

import pytest
from pydantic import BaseModel

from fhirpy.base.resource_protocol import (
    get_resource_type_from_class,
    get_resource_type_id_and_class,
)
from fhirpy.base.utils import clean_empty_values, remove_nulls_from_dicts, set_by_path


def test_get_resource_type_from_class_for_pydantic_model_value():
    class PatientResource(BaseModel):
        resourceType: Literal["PatientResource"] = "PatientResource"  # noqa: N815

    assert get_resource_type_from_class(PatientResource) == "PatientResource"


def test_get_resource_type_from_class_for_pydantic_model_annotation_evaluates_type_hints_once():
    class PatientResource(BaseModel):
        resourceType: Literal["PatientResource"]  # noqa: N815

    with patch(
        "fhirpy.base.resource_protocol.get_type_hints", wraps=get_type_hints
    ) as get_type_hints_spy:
        assert get_resource_type_from_class(PatientResource) == "PatientResource"
        assert get_resource_type_from_class(PatientResource) == "PatientResource"
    assert get_type_hints_spy.call_count == 1


class Patient(BaseModel):
    resourceType: Literal["Patient"] = "Patient"  # noqa: N815
    id: str


def test_get_resource_type_id_and_class_for_resource():
    patient = Patient(id="patient")

    assert get_resource_type_id_and_class(patient, None) == ("Patient", "patient", Patient)


def test_get_resource_type_id_and_class_for_resource_class_id_missing():
    assert get_resource_type_id_and_class(Patient, None) == ("Patient", None, Patient)


def test_get_resource_type_id_and_class_for_resource_class_with_id():
    assert get_resource_type_id_and_class(Patient, "patient") == ("Patient", "patient", Patient)


def test_get_resource_type_id_and_class_for_resource_class_with_ref():
    assert get_resource_type_id_and_class(Patient, "Patient/patient") == (
        "Patient",
        "patient",
        Patient,
    )


def test_get_resource_type_id_and_class_for_resource_class_with_ref_mismatch():
    with pytest.raises(TypeError):
        get_resource_type_id_and_class(Patient, "Practitioner/patient")


def test_get_resource_type_id_and_class_for_ref():
    assert get_resource_type_id_and_class("Patient/patient", None) == (
        "Patient",
        "patient",
        None,
    )


def test_remove_nulls_from_dicts():
    assert remove_nulls_from_dicts({}) == {}
    assert remove_nulls_from_dicts({"item": []}) == {"item": []}
    assert remove_nulls_from_dicts({"item": [None]}) == {"item": [None]}
    assert remove_nulls_from_dicts({"item": [None, {"item": None}]}) == {"item": [None, {}]}
    assert remove_nulls_from_dicts({"item": [None, {"item": None}, {}]}) == {"item": [None, {}, {}]}


def test_clean_empty_values():
    assert clean_empty_values({}) == {}
    assert clean_empty_values({"str": ""}) == {"str": ""}
    assert clean_empty_values({"nested": {"nested2": [{}]}}) == {"nested": {"nested2": [None]}}
    assert clean_empty_values({"nested": {"nested2": {}}}) == {}
    assert clean_empty_values({"item": []}) == {}
    assert clean_empty_values({"item": []}) == {}
    assert clean_empty_values({"item": [None]}) == {"item": [None]}
    assert clean_empty_values({"item": [None, {"item": None}]}) == {"item": [None, {"item": None}]}
    assert clean_empty_values({"item": [None, {"item": None}, {}]}) == {
        "item": [None, {"item": None}, None]
    }


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (["name", 0, "given", 0], {"name": [{"given": ["x"]}]}),
        (["extension", 0, 0], {"extension": [["x"]]}),
        (["a", 0, 0, "b"], {"a": [[{"b": "x"}]]}),
        (["meta", "versionId"], {"meta": {"versionId": "x"}}),
    ],
)
def test_set_by_path_creates_missing_containers(path, expected):
    resource = {}
    set_by_path(resource, path, "x")
    assert resource == expected


def test_set_by_path_does_not_extend_existing_lists():
    resource = {"name": [{"family": "Doe"}]}
    with pytest.raises(IndexError):
        set_by_path(resource, ["name", 1, "family"], "Roe")
    with pytest.raises(IndexError):
        set_by_path({"a": [[]]}, ["a", 0, 0], "x")
