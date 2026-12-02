import importlib

import pytest
import streamlit as st


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("GYM_DB_PATH", str(tmp_path / "test.db"))
    st.cache_resource.clear()
    from services.persistence import exercise_repository

    module = importlib.reload(exercise_repository)
    module.init_db()
    yield module
    st.cache_resource.clear()


def test_get_or_create_user_is_idempotent(repo):
    a, b = repo.get_or_create_user("rati"), repo.get_or_create_user("rati")
    assert a["id"] == b["id"]
    assert repo.get_or_create_user("other")["id"] != a["id"]


def test_same_day_sets_are_merged_into_one_row(repo):
    uid = repo.get_or_create_user("rati")["id"]
    repo.add_exercise(uid, "Squats", reps=10, sets=1, time=30.4)
    repo.add_exercise(uid, "Squats", reps=20, sets=2, time=60.6)
    rows = repo.get_users_exercises(uid)
    assert len(rows) == 1  # the original SQL never matched, so every set became a new row
    assert (rows[0]["reps"], rows[0]["sets"], rows[0]["time"]) == (30, 3, 30 + 61)


def test_different_exercises_and_users_are_kept_apart(repo):
    a, b = repo.get_or_create_user("a")["id"], repo.get_or_create_user("b")["id"]
    repo.add_exercise(a, "Squats", 10, 1, 5)
    repo.add_exercise(a, "Lunges", 8, 1, 5)
    repo.add_exercise(b, "Squats", 99, 9, 5)
    assert {r["exercise_name"] for r in repo.get_users_exercises(a)} == {"Squats", "Lunges"}
    assert [r["reps"] for r in repo.get_users_exercises(b)] == [99]
