"""Family trees: the graph rules (`lineage`) and outside records."""

import tomllib

from fontex_db import lineage, outside

FAMILIES = {"inter": {"name": "Inter"}, "roboto": {"name": "Roboto"}}

RECORD = '''\
id = "san-francisco"
name = "San Francisco"
designers = []
foundry = "Apple"
licence = "proprietary"

[[predecessors]]
name = "Helvetica"
id = "helvetica"
relation = "influenced-by"
kind = "documented"
source = "https://example.org/sf"

[[sources]]
url = "https://example.org/sf"
backs = "Apple; after Helvetica"
'''

OUTSIDE = {"san-francisco": {"name": "San Francisco"},
           "helvetica": {"name": "Helvetica"}}


def _problems(text: str) -> list[str]:
    return outside.problems(tomllib.loads(text), text, FAMILIES, OUTSIDE)


def test_a_sound_record_has_no_problems():
    assert _problems(RECORD) == []


def test_a_record_takes_no_familys_id_or_name():
    text = RECORD.replace('id = "san-francisco"', 'id = "inter"') \
                 .replace('name = "San Francisco"', 'name = "Roboto"')

    assert _problems(text) == [
        "id 'inter' is a family's: a family in the catalogue needs no "
        "outside record",
        "name 'Roboto' is the family 'roboto''s",
    ]


def test_a_record_follows_the_predecessor_rules():
    text = RECORD.replace('id = "helvetica"', 'id = "helvetica-x"') \
                 .replace('source = "https://example.org/sf"',
                          'source = "https://example.org/other"')

    assert _problems(text) == [
        "predecessors: 'helvetica-x' has no record: write "
        "outside/helvetica-x.toml first",
        "predecessors: Helvetica's source https://example.org/other is "
        "not in `[[sources]]`: list the page there with what it backs",
    ]


def test_a_loop_is_found_once_from_its_smallest_id():
    links = {
        "inter": ["roboto", "san-francisco"],
        "san-francisco": ["helvetica"],
        "helvetica": ["akzidenz-grotesk", "san-francisco"],
        "roboto": [],
    }

    assert lineage.cycles(links) == [
        ["helvetica", "san-francisco", "helvetica"]]


def test_a_tree_without_loops_passes():
    links = {"inter": ["san-francisco"], "san-francisco": ["helvetica"],
             "roboto": ["helvetica"]}

    assert lineage.cycles(links) == []


def test_an_outside_record_nobody_names_is_an_orphan():
    assert lineage.orphans({"helvetica", "gill-sans"}, {"helvetica"}) == [
        "gill-sans"]


def test_every_relation_belongs_to_one_kind():
    relations = [r for words in lineage.KINDS.values() for r in words]

    assert len(relations) == len(set(relations))
