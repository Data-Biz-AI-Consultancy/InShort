"""OpenAPI surfaces expose the tiered Preference enum and export params."""

from app.main import app
from app.models import Preference


def test_preference_enum_includes_gold():
    assert {member.value for member in Preference} == {
        "not_useful",
        "useful",
        "gold",
    }


def test_openapi_preference_enum_includes_gold():
    schema = app.openapi()
    components = schema["components"]["schemas"]
    preference = components.get("Preference")
    assert preference is not None
    assert set(preference["enum"]) == {"not_useful", "useful", "gold"}


def test_openapi_export_query_params():
    schema = app.openapi()
    export_path = schema["paths"]["/api/export"]["get"]
    params = {param["name"]: param for param in export_path.get("parameters", [])}
    assert "min_preference" in params
    assert "source_id" in params
    assert "limit" in params
    min_schema = params["min_preference"]["schema"]
    refs = [min_schema.get("$ref", "")]
    refs.extend(item.get("$ref", "") for item in min_schema.get("anyOf", []))
    assert any(ref.endswith("/Preference") for ref in refs)
    assert schema["info"]["version"] == "0.5.0"
