from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import voice_agent.main as main
from voice_agent.evaluations import EvaluationScenario, default_evaluation_scenarios, run_agent_evaluation
from voice_agent.storage.database import Database


class AgentEvaluationTest(unittest.TestCase):
    def test_default_evaluation_run_is_saved_without_polluting_owner_records(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "test.sqlite3")

            run = run_agent_evaluation(db)
            scenario_ids = {scenario.id for scenario in default_evaluation_scenarios()}

            self.assertEqual(run["status"], "passed")
            self.assertEqual(run["scenario_count"], len(default_evaluation_scenarios()))
            self.assertEqual(run["failed_count"], 0)
            self.assertTrue(run["uses_scratch_database"])
            self.assertEqual(len(run["results"]), len(default_evaluation_scenarios()))
            self.assertIn("transfer_request_logs_intent", scenario_ids)
            self.assertIn("abusive_caller_uses_end_call", scenario_ids)
            self.assertIn("provider_outage_creates_owner_task", scenario_ids)
            self.assertEqual(db.list_follow_up_tasks(), [])
            self.assertEqual(db.list_tool_calls(), [])

            listed = db.list_agent_evaluations()
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["id"], run["id"])
            self.assertNotIn("results", listed[0])

            loaded = db.get_agent_evaluation(run["id"])
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["results"][0]["status"], "passed")

    def test_selection_is_ordered_unique_and_independent_of_other_scenarios(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "test.sqlite3")
            booking = "booking_request_missing_phone"
            selected = run_agent_evaluation(db, ["callback_request_task", booking, booking])
            self.assertEqual([r["id"] for r in selected["results"]], ["callback_request_task", booking])
            alone = run_agent_evaluation(db, [booking])
            self.assertEqual(selected["results"][1]["actual"], alone["results"][0]["actual"])
            self.assertEqual(selected["results"][1]["tool_calls"], ["create_booking"])
            self.assertEqual(selected["results"][1]["task_types"], ["booking_request"])

    def test_hours_and_complete_request_are_checked_without_live_data(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "test.sqlite3")
            db.upsert_business_profile("Private hours", "Private business")
            run = run_agent_evaluation(db, ["business_hours_lookup", "booking_request_retry"])
            self.assertEqual(run["passed_count"], 2)
            self.assertNotIn("Private", str(run))
            hours, retry = db.get_agent_evaluation(run["id"])["results"]
            self.assertEqual(hours["task_types"], [])
            self.assertEqual(retry["tool_calls"], ["check_availability", "create_booking", "create_booking"])
            self.assertEqual(retry["task_types"], ["booking_request"])
            self.assertEqual(retry["actual"]["confirmation_status"], "request_captured_not_confirmed")
            self.assertEqual(db.list_follow_up_tasks(), [])

    def test_unexpected_side_effect_fails_one_scenario_and_keeps_the_evidence(self) -> None:
        def unexpected_task(scratch):
            scratch.create_follow_up_task(type="callback", title="Unexpected", summary="")
            return {"status": "ok"}

        bad = EvaluationScenario("bad", "Unexpected task", "", unexpected_task)
        good = default_evaluation_scenarios()[0]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "test.sqlite3")
            with patch("voice_agent.evaluations.default_evaluation_scenarios", return_value=[bad, good]):
                run = run_agent_evaluation(db)
            self.assertEqual(run["failed_count"], 1)
            failed, passed = run["results"]
            self.assertEqual(failed["task_types"], ["callback"])
            self.assertIn("Expected follow-up tasks", failed["errors"][0])
            self.assertEqual(failed["actual"]["status"], "ok")
            self.assertEqual(passed["status"], "passed")
            self.assertEqual(db.list_follow_up_tasks(), [])

    def test_unknown_scenario_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "test.sqlite3")

            with self.assertRaises(ValueError):
                run_agent_evaluation(db, ["missing_scenario"])

    def test_evaluation_routes_call_runner(self) -> None:
        original_db = main.db
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                main.db = Database(Path(tmp) / "test.sqlite3")

                scenarios = asyncio.run(main.list_evaluation_scenarios())
                self.assertGreaterEqual(len(scenarios["scenarios"]), 1)

                response = asyncio.run(main.run_evaluations(main.AgentEvaluationRunRequest(scenario_ids=[])))
                self.assertEqual(response["run"]["status"], "passed")

                runs = asyncio.run(main.list_evaluation_runs())
                self.assertEqual(len(runs["runs"]), 1)

                detail = asyncio.run(main.get_evaluation_run(response["run"]["id"]))
                self.assertEqual(detail["run"]["id"], response["run"]["id"])
                self.assertEqual(detail["run"]["status"], "passed")
        finally:
            main.db = original_db


if __name__ == "__main__":
    unittest.main()
