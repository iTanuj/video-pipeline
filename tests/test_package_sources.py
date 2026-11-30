"""Packaging cleanup: cited-source filtering, cleanliness, consistency warnings.

Offline and model-free: everything here calls the pure helpers, never a routed
completion.
"""

from __future__ import annotations

import pytest

from studio import package


# --- research parsing --------------------------------------------------------


RESEARCH = """# Research

**C1. Light zones.** Sunlight reaches about 200 m. Sources: S1. Confidence H.

**C2. Colour order.** Red is absorbed first. Sources: S3, S4, S33. Confidence H.

**C3. Depths.** Average depth 3,682 m. Sources: S2, S7. Confidence H.

**C4. No sources.** Nothing recorded here. Confidence L.
"""


def test_claims_from_research_maps_each_claim():
    claims = package.claims_from_research(RESEARCH)
    assert claims["C1"] == ["S1"]
    assert claims["C2"] == ["S3", "S4", "S33"]
    assert claims["C3"] == ["S2", "S7"]


def test_claims_from_research_skips_claims_without_sources():
    assert "C4" not in package.claims_from_research(RESEARCH)


def test_claims_from_research_handles_an_empty_document():
    assert package.claims_from_research("") == {}


def test_claims_from_sources_uses_the_supports_lists():
    sources = [
        {"id": "S1", "supports": ["C1"]},
        {"id": "S2", "supports": ["C1", "C3"]},
        {"id": "S3"},
    ]
    claims = package.claims_from_sources(sources)
    assert claims["C1"] == ["S1", "S2"]
    assert claims["C3"] == ["S2"]


# --- cited_sources -----------------------------------------------------------


def source(id_, publisher, title, supports=None):
    entry = {"id": id_, "publisher": publisher, "title": title, "url": f"https://example.test/{id_}"}
    if supports:
        entry["supports"] = supports
    return entry


def script_with_claims(*claims):
    return {"lines": [{"text": f"line {index}", "claim_ids": list(items)} for index, items in enumerate(claims)]}


def test_cited_sources_keeps_only_claims_the_script_uses():
    sources = [
        source("S1", "NOAA", "Light zones", ["C1"]),
        source("S2", "NOAA", "Depths", ["C3"]),
        source("S3", "Wikipedia", "Unrelated", ["C9"]),
    ]
    script = script_with_claims(["C1"], ["C3"])
    cited = package.cited_sources(script, sources)
    assert [item["id"] for item in cited] == ["S1", "S2"]


def test_cited_sources_falls_back_when_no_claim_information_exists():
    """A production with no claim ids must still list its sources."""
    sources = [source("S1", "NOAA", "Light zones"), source("S2", "MBARI", "Glow")]
    cited = package.cited_sources({"lines": [{"text": "no claims"}]}, sources)
    assert [item["id"] for item in cited] == ["S1", "S2"]


def test_cited_sources_reads_claim_ids_from_research_markdown():
    """sources.json carries no `supports`, so only the markdown can resolve C3."""
    sources = [
        {"id": "S2", "publisher": "NOAA", "title": "Two", "url": "https://example.test/S2"},
        {"id": "S7", "publisher": "NOAA", "title": "Seven", "url": "https://example.test/S7"},
        {"id": "S9", "publisher": "NOAA", "title": "Nine", "url": "https://example.test/S9"},
    ]
    cited = package.cited_sources(script_with_claims(["C3"]), sources, RESEARCH)
    assert [item["id"] for item in cited] == ["S2", "S7"]


def test_cited_sources_prefers_primary_publishers():
    sources = [
        source("S1", "Wikipedia", "Secondary summary", ["C1"]),
        source("S2", "NOAA National Ocean Service", "Primary record", ["C1"]),
    ]
    cited = package.cited_sources(script_with_claims(["C1"]), sources)
    assert cited[0]["id"] == "S2"


def test_cited_sources_treats_live_science_as_secondary():
    """'Live Science' contains 'science' but is not peer reviewed."""
    sources = [
        source("S1", "Live Science (secondary)", "News rewrite", ["C1"]),
        source("S2", "Nature (peer reviewed)", "The paper", ["C1"]),
    ]
    cited = package.cited_sources(script_with_claims(["C1"]), sources)
    assert cited[0]["id"] == "S2"


def test_cited_sources_caps_at_five():
    titles = [
        "Light zones of the open ocean",
        "Average depth of the sea floor",
        "Pressure at the deepest point",
        "Bioluminescence in Monterey Bay",
        "Vent shrimp eyes and floodlights",
        "Marine snow and sinking carbon",
        "Anglerfish lures and bacteria",
        "Colour loss with depth",
        "Red light and deep-sea fish",
        "Submersible lighting practice",
        "Deep-sea camera platforms",
    ]
    sources = [source(f"S{index + 1}", "NOAA", titles[index], ["C1"]) for index in range(len(titles))]
    cited = package.cited_sources(script_with_claims(["C1"]), sources)
    assert len(cited) == package.MAX_LISTED_SOURCES


def test_cited_sources_deduplicates_the_same_paper():
    sources = [
        source("S1", "Nature", "Are vent shrimps blinded by science? Nature 398:116", ["C1"]),
        source("S2", "NERC Open Research Archive", "Are vent shrimps blinded by science?", ["C1"]),
    ]
    cited = package.cited_sources(script_with_claims(["C1"]), sources)
    assert len(cited) == 1


def test_cited_sources_ignores_unknown_claim_ids():
    sources = [source("S1", "NOAA", "Known", ["C1"])]
    cited = package.cited_sources(script_with_claims(["C99"]), sources)
    # Nothing resolves, so the original list survives rather than vanishing.
    assert [item["id"] for item in cited] == ["S1"]


def test_cited_sources_with_no_sources_is_empty():
    assert package.cited_sources(script_with_claims(["C1"]), []) == []


# --- title cleaning ----------------------------------------------------------


def test_clean_source_title_strips_parentheticals():
    assert package.clean_source_title("Deep light (background)") == "Deep light"


def test_clean_source_title_strips_brackets():
    assert package.clean_source_title("Deep light [archived]") == "Deep light"


def test_clean_source_title_removes_a_repeated_publisher_prefix():
    assert (
        package.clean_source_title("Nature: Are vent shrimps blinded?", "Nature")
        == "Are vent shrimps blinded?"
    )


def test_clean_source_title_leaves_a_distinct_title_alone():
    assert package.clean_source_title("Why is the ocean blue?", "NOAA") == "Why is the ocean blue?"


# --- sources section ---------------------------------------------------------


def test_sources_section_uses_publisher_title_url():
    section = package._sources_section(
        [{"publisher": "NOAA", "title": "Light (fact sheet)", "url": "https://example.test/a"}]
    )
    assert section.splitlines()[0] == "Sources:"
    assert section.splitlines()[1] == "- NOAA: Light · https://example.test/a"


def test_sources_section_lists_at_most_five():
    many = [source(f"S{index}", "NOAA", f"Title {index}") for index in range(1, 10)]
    lines = package._sources_section(many).splitlines()
    assert len(lines) == 1 + package.MAX_LISTED_SOURCES


def test_sources_section_without_sources_says_so():
    assert package._sources_section([]) == "Sources: none recorded."


def test_sources_section_survives_a_missing_publisher():
    section = package._sources_section([{"title": "A title", "url": "https://example.test/a"}])
    assert "- A title · https://example.test/a" in section


# --- spelling ----------------------------------------------------------------


def test_spelling_warning_when_description_drifts_from_script():
    warnings = package.spelling_warnings(
        "Three and a half kilometres down.", "It is 3.5 kilometers down."
    )
    assert warnings
    assert "kilometres" in warnings[0]


def test_spelling_warning_against_house_style_when_script_is_silent():
    warnings = package.spelling_warnings("A colour like no other.", "It glows.", spelling="us")
    assert warnings
    assert "colour" in warnings[0]


def test_spelling_accepts_matching_us_style():
    assert package.spelling_warnings("A color like no other.", "The color is red.", "us") == []


def test_spelling_accepts_matching_uk_style():
    assert package.spelling_warnings("A colour like no other.", "The colour is red.", "uk") == []


def test_spelling_examples_follow_the_configured_style():
    assert "meters" in package.spelling_examples("us")
    assert "metres" in package.spelling_examples("uk")


# --- depth -------------------------------------------------------------------


def timeline_with_readout(readout):
    return {
        "captions": [],
        "scenes": [{"id": "S01", "props": {"readout": readout}}],
    }


def test_depth_warning_when_description_disagrees_with_screen():
    script = {"lines": [{"text": "Three and a half kilometers down."}]}
    warnings = package.depth_warnings("We go 3,682 m down.", script, timeline_with_readout("6,000 M"))
    assert warnings
    assert "3682" in warnings[0].replace(",", "")


def test_depth_passes_when_numbers_agree():
    script = {"lines": [{"text": "We go 3,682 m down."}]}
    assert package.depth_warnings("3,682 m down.", script, timeline_with_readout("3,682 M")) == []


def test_depth_ignores_text_without_numbers():
    script = {"lines": [{"text": "Down we go."}]}
    assert package.depth_warnings("Down we go.", script, timeline_with_readout("DEEP")) == []


def test_depth_normalises_kilometres_to_metres():
    script = {"lines": [{"text": "Almost 11 km down."}]}
    assert package.depth_warnings("Almost 11 km down.", script, timeline_with_readout("11,000 M")) == []


def test_depth_warning_lists_the_known_numbers():
    script = {"lines": [{"text": "Down 100 m."}]}
    warnings = package.depth_warnings("Down 900 m.", script, {"captions": [], "scenes": []})
    assert warnings and "100" in warnings[0]


# --- absolute claims (review N9) ---------------------------------------------


def test_quantifier_warning_when_description_states_more_than_the_script():
    """The review's exact failure: "Every eye" over a script that says "Most"."""
    script = {"lines": [{"text": "Most eyes down there are built for blue."}]}
    warnings = package.quantifier_warnings(
        "Every eye down there is built for blue.", script
    )
    assert len(warnings) == 1
    assert "every" in warnings[0]
    assert "Most eyes down there" in warnings[0]


def test_quantifier_accepts_the_script_hedge():
    script = {"lines": [{"text": "Most eyes down there are built for blue."}]}
    assert package.quantifier_warnings("Most eyes down there are built for blue.", script) == []


def test_quantifier_accepts_the_same_word_in_the_script():
    script = {"lines": [{"text": "Nothing you can see is looking back."}]}
    assert package.quantifier_warnings("Nothing looks back at you.", script) == []


def test_quantifier_ignores_a_hedged_universal():
    script = {"lines": [{"text": "Most of it is empty."}]}
    for text in ("Almost nothing is down there.", "Nearly all of it is water.", "Hardly any light."):
        assert package.quantifier_warnings(text, script) == []


def test_quantifier_matches_each_sentence_to_its_own_script_line():
    script = {
        "lines": [
            {"text": "Most eyes down there are built for blue."},
            {"text": "Its dinner never sees it coming."},
        ]
    }
    warnings = package.quantifier_warnings(
        "Every eye is built for blue. Its dinner never sees it coming.", script
    )
    assert len(warnings) == 1
    assert "every" in warnings[0]


def test_quantifier_checks_the_multi_word_claim():
    script = {"lines": [{"text": "Something is out there."}]}
    warnings = package.quantifier_warnings("No one is out there.", script)
    assert warnings and "no one" in warnings[0]


def test_quantifier_warnings_skips_an_empty_script():
    assert package.quantifier_warnings("Every eye is watching.", {"lines": []}) == []


def test_absolute_claims_list_is_the_configured_set():
    assert package.absolute_claims("Every eye, all of them, nothing else, only this") == [
        "all",
        "every",
        "nothing",
        "only",
    ]


def test_honesty_warnings_cover_titles_and_the_pinned_comment():
    script = {"lines": [{"text": "Most eyes down there are built for blue."}]}
    draft = package.PackageDraft.model_validate(
        {
            "titles": [
                "Every Eye Down There Is Built for Blue",
                "What Lives Below Your Beam?",
                "Shining a Light at 3.5 km Down",
                "The Ocean Floor at 3.5 km Down",
                "Your Beam Finds Almost Nothing",
                "What If the Light Found You?",
            ],
            "description": "Every eye down there is built for blue.",
            "hashtags": ["#ocean", "#deepsea", "#Shorts"],
            "tags": [
                "ocean", "deep sea", "flashlight", "what if", "science",
                "marine snow", "bioluminescence", "shorts", "deep ocean",
                "pressure", "darkness",
            ],
            "pinned_comment": "Would every eye down there really be built for blue?",
        }
    )
    warnings = package.honesty_warnings(draft, script)
    assert any("description" in item for item in warnings)
    assert any("title" in item for item in warnings)
    assert any("pinned comment" in item for item in warnings)


def test_honesty_warnings_can_skip_the_description():
    script = {"lines": [{"text": "Most eyes are blue."}]}
    draft = package.PackageDraft.model_validate(
        {
            "titles": [
                "What Lives Below Your Beam?",
                "Shining a Light at 3.5 km Down",
                "The Ocean Floor at 3.5 km Down",
                "Your Beam Finds Almost Nothing",
                "What If the Light Found You?",
                "A Light in the Dark Water",
            ],
            "description": "Every eye down there is built for blue.",
            "hashtags": ["#ocean", "#deepsea", "#Shorts"],
            "tags": [
                "ocean", "deep sea", "flashlight", "what if", "science",
                "marine snow", "bioluminescence", "shorts", "deep ocean",
                "pressure", "darkness",
            ],
            "pinned_comment": "What would you look for first?",
        }
    )
    assert package.honesty_warnings(draft, script, include_description=False) == []


# --- consistency_warnings ----------------------------------------------------


def config(spelling="us"):
    return package.PackageConfig(spelling=spelling)


def test_consistency_warnings_combines_spelling_and_depth():
    script = {"lines": [{"text": "3.5 kilometers down."}]}
    tl = timeline_with_readout("3,682 M")
    warnings = package.consistency_warnings("3.5 kilometres down at 9,000 m.", script, tl, config())
    assert len(warnings) >= 2


def test_consistency_warnings_is_empty_for_a_clean_description():
    script = {"lines": [{"text": "3.5 kilometers down."}]}
    tl = timeline_with_readout("3,500 M")
    assert package.consistency_warnings("3.5 kilometers down.", script, tl, config()) == []


def test_consistency_warnings_includes_an_overclaim():
    script = {"lines": [{"text": "Most eyes down there are built for blue."}]}
    tl = {"captions": [], "scenes": []}
    warnings = package.consistency_warnings(
        "Every eye down there is built for blue.", script, tl, config()
    )
    assert any("every" in item for item in warnings)


# --- on_screen_text ----------------------------------------------------------


def test_on_screen_text_collects_captions_and_nested_props():
    tl = {
        "captions": [{"text": "Caption words"}],
        "scenes": [{"props": {"label": {"text": "3,682 M"}, "scale": [1, 2]}}],
    }
    text = package.on_screen_text(tl)
    assert "Caption words" in text
    assert "3,682 M" in text


# --- config ------------------------------------------------------------------


def test_config_defaults_to_us_spelling():
    assert package.PackageConfig().spelling == "us"


def test_config_loads_spelling_from_the_shipped_file():
    loaded = package.load_config()
    assert loaded.spelling in {"us", "uk"}


def test_config_rejects_an_unknown_spelling(tmp_path):
    path = tmp_path / "packaging.yaml"
    path.write_text("spelling: australian\n")
    with pytest.raises(Exception):
        package.load_config(path)


# --- pinned comment ----------------------------------------------------------


def test_pinned_comment_over_the_limit_is_rejected():
    with pytest.raises(Exception):
        package.PackageDraft(
            titles=[f"Title number {index}" for index in range(6)],
            description="A hook line.\nMore context.",
            hashtags=["#Shorts", "#Ocean", "#Deep"],
            tags=[f"tag{index}" for index in range(10)],
            pinned_comment="Why does the deep sea look so empty at night, and what would you expect to find there? " * 3,
        )


def test_pinned_comment_at_the_limit_is_accepted():
    comment = ("a" * (package.PINNED_COMMENT_MAX_CHARS - 1)) + "?"
    assert len(comment) == package.PINNED_COMMENT_MAX_CHARS
    draft = package.PackageDraft(
        titles=[f"Title number {index}" for index in range(6)],
        description="A hook line.\nMore context.",
        hashtags=["#Shorts", "#Ocean", "#Deep"],
        tags=[f"tag{index}" for index in range(10)],
        pinned_comment=comment,
    )
    assert len(draft.pinned_comment) == package.PINNED_COMMENT_MAX_CHARS


def test_pinned_comment_requires_a_question():
    with pytest.raises(Exception):
        package.PackageDraft(
            titles=[f"Title number {index}" for index in range(6)],
            description="A hook line.\nMore context.",
            hashtags=["#Shorts", "#Ocean", "#Deep"],
            tags=[f"tag{index}" for index in range(10)],
            pinned_comment="A statement with no question.",
        )


def test_generation_prompt_states_the_spelling_style():
    prompt = package.generation_messages({}, {}, None, config("us"))
    text = " ".join(message["content"] for message in prompt)
    assert "American" in text
    assert "meters" in text


def test_generation_prompt_states_the_pinned_length_limit():
    prompt = package.generation_messages({}, {}, None, config())
    text = " ".join(message["content"] for message in prompt)
    assert str(package.PINNED_COMMENT_MAX_CHARS) in text


def test_sources_hide_reading_notes_and_fetch_proxies():
    from studio.package import _sources_section, public_url

    block = _sources_section([{
        "title": "A review",
        "publisher": "Journal B 175:37-44, doi 10.1/x — abstract read only",
        "url": "https://r.jina.ai/https://cors.archive.org/download/a/b.pdf",
    }])
    assert "read only" not in block
    assert "jina" not in block and "cors." not in block
    assert "https://archive.org/download/a/b.pdf" in block
    assert public_url("https://example.org/x") == "https://example.org/x"
