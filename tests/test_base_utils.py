import doctest

import pytest

from fhirpy.base import utils
from fhirpy.base.utils import (
    AttrDict,
    SearchList,
    chunks,
    convert_values,
    encode_params,
    get_by_path,
    parse_pagination_url,
    parse_path,
    remove_prefix,
    set_by_path,
    unique_everseen,
)


def test_docstring_examples():
    """The examples in the docstrings of fhirpy.base.utils are not collected by pytest."""
    result = doctest.testmod(utils)
    assert result.attempted > 0
    assert result.failed == 0


def test_chunks_keeps_the_remainder():
    assert list(chunks([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]
    assert list(chunks([], 3)) == []


def test_unique_everseen_keeps_first_occurrence_order():
    assert unique_everseen(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


def test_encode_params_percent_encodes_non_ascii_values():
    assert encode_params({"name": "王小明"}) == "name=%E7%8E%8B%E5%B0%8F%E6%98%8E"
    assert encode_params({"address-city": ["臺北市", "Zoë"]}) == (
        "address-city=%E8%87%BA%E5%8C%97%E5%B8%82&address-city=Zo%C3%AB"
    )


def test_encode_params_keeps_modifiers_chains_and_prefixes():
    assert encode_params({"date": ["ge2020-01-01", "le2020-12-31"]}) == (
        "date=ge2020-01-01&date=le2020-12-31"
    )
    assert encode_params({"subject:Patient.name": "a b", "_count": 10}) == (
        "subject:Patient.name=a%20b&_count=10"
    )


def test_parse_pagination_url_decodes_non_ascii_params():
    path, params = parse_pagination_url("/Patient?name=%E7%8E%8B&_count=10")
    assert path == "/Patient"
    assert params == {"name": ["王"], "_count": ["10"]}


def test_parse_path_rejects_other_types():
    with pytest.raises(TypeError):
        parse_path(("name", 0))


def test_get_by_path_rejects_unsupported_list_lookup():
    with pytest.raises(TypeError, match="Can not lookup by"):
        get_by_path({"name": [{"use": "official"}]}, ["name", "official"])


def test_get_by_path_returns_default_when_dict_lookup_does_not_match():
    data = {"name": [{"use": "official", "text": "王小明"}]}
    assert get_by_path(data, ["name", {"use": "official"}, "text"]) == "王小明"
    assert get_by_path(data, ["name", {"use": "nickname"}, "text"], "-") == "-"


def test_attrdict_and_searchlist_get_by_path():
    data = convert_values({"name": [{"given": ["小明"], "family": "王"}]}, lambda x: (x, False))
    assert isinstance(data, AttrDict)
    assert isinstance(data.name, SearchList)
    assert data.name[0].family == "王"
    assert data.get_by_path("name.0.given.0") == "小明"
    assert data.name.get_by_path([0, "family"]) == "王"


def test_convert_values_stops_descending_when_asked():
    data = {"keep": {"inner": [1]}, "walk": {"inner": [1]}}

    def fn(value):
        if isinstance(value, dict) and "inner" in value and value is data["keep"]:
            return value, True
        return value, False

    converted = convert_values(data, fn)
    assert type(converted["keep"]) is dict
    assert type(converted["keep"]["inner"]) is list
    assert isinstance(converted["walk"], AttrDict)
    assert isinstance(converted["walk"]["inner"], SearchList)


def test_set_by_path_creates_missing_containers():
    resource = {}
    set_by_path(resource, ["name", 0, "text"], "王小明")
    assert resource == {"name": [{"text": "王小明"}]}

    resource = {}
    set_by_path(resource, ["meta", "versionId"], "1")
    assert resource == {"meta": {"versionId": "1"}}


def test_remove_prefix():
    assert remove_prefix("Patient/123", "Patient/") == "123"
    assert remove_prefix("Practitioner/1", "Patient/") == "Practitioner/1"
