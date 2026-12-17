"""Tests for the HabitTracker core. Run with: python -m pytest -q"""

import json
from datetime import datetime, timedelta

import pytest

import habit_tracker
from habit_tracker import HabitTracker


@pytest.fixture()
def tracker(tmp_path, monkeypatch):
    """A HabitTracker backed by a temporary data file."""
    monkeypatch.setattr(habit_tracker, "DATA_FILE", tmp_path / "data.json")
    return HabitTracker()


def day(offset: int) -> str:
    return (datetime.now().date() - timedelta(days=offset)).isoformat()


class TestAddRemove:
    def test_add_habit(self, tracker):
        ok, _ = tracker.add_habit("Exercise", "30 minutes")
        assert ok
        habit = tracker.get_habits()["Exercise"]
        assert habit["description"] == "30 minutes"
        assert habit["completions"] == []

    def test_add_duplicate_rejected(self, tracker):
        tracker.add_habit("Exercise")
        ok, message = tracker.add_habit("Exercise")
        assert not ok
        assert "already exists" in message

    def test_remove_habit(self, tracker):
        tracker.add_habit("Exercise")
        ok, _ = tracker.remove_habit("Exercise")
        assert ok
        assert tracker.get_habits() == {}

    def test_remove_missing(self, tracker):
        ok, message = tracker.remove_habit("Nope")
        assert not ok
        assert "not found" in message

    def test_remove_also_clears_reminder(self, tracker):
        tracker.add_habit("Exercise")
        tracker.set_reminder("Exercise", "07:00")
        tracker.remove_habit("Exercise")
        assert tracker.get_reminders() == {}


class TestMarkDone:
    def test_mark_done_today(self, tracker):
        tracker.add_habit("Exercise")
        ok, _ = tracker.mark_done("Exercise")
        assert ok
        assert tracker.get_habits()["Exercise"]["completions"] == [day(0)]
        assert tracker.get_habits()["Exercise"]["current_streak"] == 1

    def test_mark_done_twice_same_day_rejected(self, tracker):
        tracker.add_habit("Exercise")
        tracker.mark_done("Exercise")
        ok, message = tracker.mark_done("Exercise")
        assert not ok
        assert "already marked" in message

    def test_mark_done_missing_habit(self, tracker):
        ok, message = tracker.mark_done("Nope")
        assert not ok
        assert "not found" in message

    def test_consecutive_days_build_streak(self, tracker):
        tracker.add_habit("Exercise")
        tracker.mark_done("Exercise", day(2))
        tracker.mark_done("Exercise", day(1))
        tracker.mark_done("Exercise", day(0))
        habit = tracker.get_habits()["Exercise"]
        assert habit["current_streak"] == 3
        assert habit["longest_streak"] == 3

    def test_gap_breaks_current_streak_but_keeps_longest(self, tracker):
        tracker.add_habit("Exercise")
        tracker.mark_done("Exercise", day(4))
        tracker.mark_done("Exercise", day(3))
        tracker.mark_done("Exercise", day(0))
        habit = tracker.get_habits()["Exercise"]
        assert habit["current_streak"] == 1
        assert habit["longest_streak"] == 2

    def test_unmark_done(self, tracker):
        tracker.add_habit("Exercise")
        tracker.mark_done("Exercise")
        ok, _ = tracker.unmark_done("Exercise")
        assert ok
        habit = tracker.get_habits()["Exercise"]
        assert habit["completions"] == []
        assert habit["current_streak"] == 0

    def test_unmark_not_marked_rejected(self, tracker):
        tracker.add_habit("Exercise")
        ok, message = tracker.unmark_done("Exercise")
        assert not ok
        assert "not marked" in message


class TestReminders:
    def test_set_reminder(self, tracker):
        tracker.add_habit("Exercise")
        ok, _ = tracker.set_reminder("Exercise", "07:30")
        assert ok
        assert tracker.get_reminders() == {"Exercise": "07:30"}

    def test_invalid_time_format(self, tracker):
        tracker.add_habit("Exercise")
        ok, message = tracker.set_reminder("Exercise", "7am")
        assert not ok
        assert "HH:MM" in message

    def test_reminder_missing_habit(self, tracker):
        ok, message = tracker.set_reminder("Nope", "07:00")
        assert not ok
        assert "not found" in message


class TestStats:
    def test_stats_unknown_habit(self, tracker):
        assert tracker.get_habit_stats("Nope") is None

    def test_stats_empty_habit(self, tracker):
        tracker.add_habit("Exercise")
        stats = tracker.get_habit_stats("Exercise")
        assert stats["total_completions"] == 0
        assert stats["current_streak"] == 0
        assert stats["last_completed"] is None

    def test_stats_counts_completions(self, tracker):
        tracker.add_habit("Exercise")
        tracker.mark_done("Exercise", day(0))
        tracker.mark_done("Exercise", day(1))
        stats = tracker.get_habit_stats("Exercise")
        assert stats["total_completions"] == 2
        assert stats["last_completed"] == day(0)


class TestPersistence:
    def test_data_survives_reload(self, tmp_path, monkeypatch):
        data_file = tmp_path / "data.json"
        monkeypatch.setattr(habit_tracker, "DATA_FILE", data_file)
        first = HabitTracker()
        first.add_habit("Exercise")
        first.mark_done("Exercise")

        second = HabitTracker()
        assert "Exercise" in second.get_habits()
        assert second.get_habits()["Exercise"]["completions"] == [day(0)]

    def test_data_file_is_valid_json(self, tmp_path, monkeypatch):
        data_file = tmp_path / "data.json"
        monkeypatch.setattr(habit_tracker, "DATA_FILE", data_file)
        tracker = HabitTracker()
        tracker.add_habit("Exercise")
        saved = json.loads(data_file.read_text())
        assert "Exercise" in saved["habits"]

    def test_fresh_start_without_file(self, tracker):
        assert tracker.get_habits() == {}
        assert tracker.get_reminders() == {}
