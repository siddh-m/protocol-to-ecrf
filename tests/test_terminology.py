"""US-008 — controlled terminology catalogue and matcher tests."""

from protocol_to_ecrf.terminology.matcher import (
    Catalogue,
    CodelistMatcher,
    load_catalogue,
)


def test_catalogue_validates_against_pydantic_model() -> None:
    catalogue = load_catalogue()
    assert isinstance(catalogue, Catalogue)
    assert catalogue.version == "0.1.0"
    assert len(catalogue.codelists) == 8
    oids = {c.oid for c in catalogue.codelists}
    assert "CL.YES_NO" in oids
    assert "CL.SEVERITY_CTCAE_V5" in oids
    assert "CL.SEX_AT_BIRTH" in oids


def test_label_hint_exact_match_for_sex_at_birth() -> None:
    matcher = CodelistMatcher()
    cl = matcher.match("Sex at birth")
    assert cl is not None
    assert cl.oid == "CL.SEX_AT_BIRTH"


def test_label_hint_case_insensitive_for_ctcae_severity() -> None:
    matcher = CodelistMatcher()
    cl = matcher.match("Adverse Event Grade (CTCAE)")
    assert cl is not None
    assert cl.oid == "CL.SEVERITY_CTCAE_V5"


def test_jaccard_fallback_for_enum_candidates() -> None:
    matcher = CodelistMatcher()
    # Field label doesn't match any hint, but candidate values map cleanly to yes/no.
    cl = matcher.match(
        field_label="History of smoking",
        enum_candidates=["Yes", "No"],
    )
    assert cl is not None
    assert cl.oid == "CL.YES_NO"


def test_no_match_returns_none() -> None:
    matcher = CodelistMatcher()
    assert matcher.match("Completely unrelated label with no clinical hint") is None


def test_ctcae_severity_has_five_grades() -> None:
    cl = next(c for c in load_catalogue().codelists if c.oid == "CL.SEVERITY_CTCAE_V5")
    assert len(cl.codes) == 5
    assert {c.code for c in cl.codes} == {"1", "2", "3", "4", "5"}


def test_every_nci_concept_id_is_well_formed_when_present() -> None:
    for cl in load_catalogue().codelists:
        for code in cl.codes:
            if code.nci_concept_id is not None:
                assert code.nci_concept_id.startswith("C")
                assert code.nci_concept_id[1:].isdigit()
