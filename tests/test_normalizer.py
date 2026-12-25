import json

import pytest

from matcher.taxonomy.normalizer import TAXONOMY_PATH, extract_skills


def skills(text):
    return extract_skills(text)["canonical_skills"]


def test_taxonomy_size_and_no_duplicate_aliases():
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    aliases = [a for values in taxonomy.values() for a in values]
    assert len(taxonomy) >= 60 and len(aliases) >= 80
    assert len(aliases) == len(set(aliases))


@pytest.mark.parametrize("text, expected", [
    ("NodeJS, Vue 3, C++, sklearn", ["cpp", "nodejs", "scikit-learn", "vue"]),
    ("Node.js, Vue.js, C++, scikit-learn", ["cpp", "nodejs", "scikit-learn", "vue"]),
    ("C# and .NET developer", ["csharp", "dotnet"]),
    ("I know Python.", ["python"]),
    ("Skills: Go, R, C", ["c", "go", "r"]),
    ("golang", ["go"]),
    ("React Native", ["react-native"]),
    ("Java Script", ["javascript"]),
    ("NODE   JS and PoStGrEs", ["nodejs", "postgresql"]),
])
def test_matches(text, expected):
    assert skills(text) == expected


@pytest.mark.parametrize("text", [
    "Google Analytics and good teamwork",
    "I am a go-getter and go to every class",
    "Worked in R&D",
    "Swift learner who will excel at work",
    "Ran main.py on digits",
])
def test_false_positive_traps(text):
    assert skills(text) == []


def test_google_sheets_is_not_go():
    assert skills("Google Sheets & good leadership") == ["google-sheets"]


def test_react_does_not_give_r():
    assert skills("React") == ["react"]


def test_duplicates_are_removed():
    result = extract_skills("Python, python3, PYTHON, Python")
    assert result["canonical_skills"] == ["python"]
    assert result["matched_aliases"] == ["PYTHON", "Python", "python3"]


@pytest.mark.parametrize("text", ["", "   ", None])
def test_empty_text(text):
    assert extract_skills(text) == {"canonical_skills": [], "matched_aliases": []}


@pytest.mark.parametrize("raw", [
    "NodeJS", "node js", "JS", "Java Script", "TS", "Postgres", "postgre sql",
    "sklearn", "Scikit Learn", "ReactJS", "React.js", "K8s", "PowerBI", "CICD",
    "ci-cd", "REST API", "RESTful APIs", " excel", "python ",
])
def test_week1_messy_spellings_are_known(raw):
    assert len(skills(raw)) == 1
