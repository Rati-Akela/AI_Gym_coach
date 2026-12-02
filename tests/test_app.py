"""Headless UI test of the login and workout-plan flow (the camera itself is covered by the browser check)."""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

MAIN = str(Path(__file__).resolve().parent.parent / "main.py")


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("GYM_DB_PATH", str(tmp_path / "ui.db"))
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    st.cache_resource.clear()
    yield AppTest.from_file(MAIN, default_timeout=60).run()
    st.cache_resource.clear()


def test_login_wall_blocks_until_a_name_is_given(app):
    assert not app.exception
    assert any("Please enter a username" in m.value for m in app.markdown)
    app.text_input[0].set_value("   ").run()
    app.button[0].click().run()
    assert any("cannot be empty" in e.value for e in app.error)


def test_login_then_plan_screen(app):
    app.text_input[0].set_value("rati").run()
    app.button[0].click().run()
    assert not app.exception
    assert "Login as rati" in app.sidebar.caption[0].value
    assert app.sidebar.selectbox[0].options[:2] == ["Squats", "Push-ups"]
    assert any("No workout history" in i.value for i in app.info)


def test_plan_form_offers_strictness_and_rejects_zero_targets(app):
    app.text_input[0].set_value("rati").run()
    app.button[0].click().run()
    strictness = [s for s in app.sidebar.selectbox if s.label == "Form strictness"][0]
    assert strictness.options == ["Strict", "Normal", "Lenient"] and strictness.value == "Normal"
    assert all(n.min == 1 for n in app.sidebar.number_input)  # a workout needs at least 1 set of 1 rep
