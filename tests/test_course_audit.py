"""Actual course fixture and deliberately corrupted inputs; no simulated pupils."""
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.course_support.audit import audit_bundle, load_bundle
from tools.course_support.math_checks import check_task


class CourseAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(__file__).resolve().parents[1] / "courses/vi-vn-grade-1-math"
        cls.base = load_bundle(cls.folder)

    def setUp(self):
        self.course, self.sessions, self.profile, self.exams, _ = copy.deepcopy(self.base)

    def report(self):
        return audit_bundle(self.course, self.sessions, self.profile, self.exams)

    def rejects(self, marker):
        report = self.report()
        self.assertFalse(report["passed"])
        self.assertTrue(any(marker in e for e in report["errors"]), report["errors"])

    def test_authored_course_passes_only_declared_audit_scope(self):
        report = self.report()
        self.assertTrue(report["passed"], report["errors"])
        self.assertEqual(report["counts"], {"sessions": 105, "outcomes": 24,
                                           "keys_recomputed": 111, "observational_tasks": 14})
        self.assertEqual(report["strands"], {"number": 84, "geometry": 16, "experience": 5})
        self.assertEqual(report["learning_effectiveness"], "not_assessed")
        self.assertEqual(report["learner_pilot"], "not_run")

    def test_missing_solid_requirement_cannot_be_hidden_in_a_polished_course(self):
        for session in self.sessions:
            session["standard_ids"] = [r for r in session["standard_ids"] if r != "R14"]
        self.course["outcomes"] = [o for o in self.course["outcomes"] if "R14" not in o["standard_ids"]]
        self.rejects("COVERAGE")

    def test_deleting_requirement_from_profile_does_not_reduce_target(self):
        self.profile["requirements"] = [r for r in self.profile["requirements"] if r["id"] != "R22"]
        self.rejects("PROFILE_REQUIREMENTS")

    def test_outcomes_need_matching_practice_and_assessment(self):
        self.course["outcomes"][0]["practice_ids"] = ["P999"]
        self.rejects("ALIGNMENT")
        self.course["outcomes"][0]["practice_ids"] = ["P002"]
        self.rejects("ALIGNMENT")

    def test_duplicate_and_missing_periods_fail(self):
        self.sessions[-1] = copy.deepcopy(self.sessions[-2])
        self.rejects("PERIOD_SEQUENCE")
        self.rejects("DUPLICATE_ID")

    def test_time_budget_mismatch_and_hidden_homework_fail(self):
        self.sessions[0]["activity_minutes"][0] += 1
        self.sessions[1]["mandatory_homework_minutes"] = 20
        self.rejects("TIME_BUDGET")
        self.rejects("HIDDEN_HOMEWORK")

    def test_prerequisite_cycle_and_future_dependency_fail(self):
        self.course["units"][0]["prerequisite_unit_ids"] = ["U02"]
        self.rejects("PREREQUISITE_CYCLE")
        self.rejects("PREREQUISITE_ORDER")

    def test_wrong_arithmetic_key_fails(self):
        self.sessions[18]["exit_task"]["answer"] = 99
        self.rejects("ANSWER_KEY")

    def test_borrowing_carrying_and_multiplication_fail(self):
        cases = [([28, 17], ["+"], 45, "CARRYING"),
                 ([52, 8], ["-"], 44, "BORROWING"),
                 ([3, 4], ["*"], 12, "ARITHMETIC_SCOPE")]
        for values, operators, answer, marker in cases:
            with self.subTest(marker=marker):
                task = dict(prompt="Test", kind="arithmetic", operands=values,
                            operators=operators, answer=answer)
                failures, verified = check_task(task)
                self.assertFalse(verified)
                self.assertTrue(any(marker in e for e in failures), failures)

    def test_facts_to_ten_and_whole_tens_remain_allowed(self):
        for values, operator, answer in [([6, 4], "+", 10), ([10, 6], "-", 4),
                                        ([100, 40], "-", 60), ([90, 10], "+", 100)]:
            with self.subTest(values=values):
                self.assertEqual(check_task(dict(prompt="Test", kind="arithmetic", operands=values,
                                                 operators=[operator], answer=answer)), ([], True))

    def test_two_step_order_and_intermediate_range_are_checked(self):
        failures, _ = check_task(dict(prompt="Test", kind="arithmetic", operands=[9, 2, 1],
                                     operators=["-", "+"], answer=6))
        self.assertTrue(any("ANSWER_KEY" in e for e in failures))
        failures, _ = check_task(dict(prompt="Test", kind="arithmetic", operands=[100, 10, 10],
                                     operators=["+", "-"], answer=100))
        self.assertTrue(any("NUMBER_RANGE" in e for e in failures))

    def test_five_number_order_and_half_hour_fail(self):
        self.sessions[15]["exit_task"].update(values=[1, 2, 3, 4, 5], answer=[1, 2, 3, 4, 5])
        self.sessions[91]["exit_task"]["minute"] = 30
        self.rejects("ORDER_SCOPE")
        self.rejects("CLOCK_SCOPE")

    def test_calendar_day_mismatch_fails(self):
        self.sessions[92]["exit_task"]["answer"]["weekday"] = 0
        self.rejects("ANSWER_KEY")

    def test_nonreader_support_and_grade_scope_are_explicit(self):
        self.sessions[0]["reading_required"] = True
        self.course["learner_profile"]["stage"] = "AL2"
        self.rejects("READING_DEPENDENCY")
        self.rejects("LEARNER_SCOPE")

    def test_exam_cannot_assess_before_instruction_or_use_decimal_points(self):
        self.exams["groups"][1]["period"] = 5
        self.exams["groups"][0]["items"][0]["points"] = 0.5
        self.rejects("ASSESSMENT_BEFORE_PRACTICE")
        self.rejects("EXAM_POINTS")

    def test_exam_has_ten_questions_worth_one_point_each(self):
        items = self.exams["groups"][0]["items"]
        for first, second in ((0, 2), (2, 0)):
            with self.subTest(points=(first, second)):
                items[0]["points"], items[1]["points"] = first, second
                self.rejects("EXAM_POINTS")
        items[0]["points"] = items[1]["points"] = 1
        extra = items.pop()
        self.rejects("EXAM_POINTS")
        items.extend([extra, dict(extra, id="extra")])
        self.rejects("EXAM_POINTS")

    def test_question_with_a_computable_key_cannot_be_left_to_observation(self):
        items = self.exams["groups"][1]["items"]
        for index, item in enumerate(items):
            with self.subTest(id=item["id"]):
                items[index] = dict(item, kind="observation", answer="Theo cô.")
                self.rejects(f"{item['id']}: OBSERVATION_KEY")
                items[index] = item
        plain = {k: v for k, v in items[0].items() if k != "value"}
        for answer in ("69", "69.", "69\n", " 3, 13, 30 ", "<", "8 quả", "8 que tính.", "15 cm", "15cm"):
            with self.subTest(answer=answer):
                items[0] = dict(plain, kind="observation", answer=answer)
                self.rejects("CN-01: OBSERVATION_KEY")
        for answer in ("C", "2 bạn đều đếm đúng."):
            items[0] = dict(plain, kind="observation", answer=answer)
            self.assertEqual(self.report()["errors"], [])

    def test_printed_sum_or_comparison_must_use_the_kind_that_recomputes_it(self):
        task = self.sessions[19]["exit_task"]
        kept = {k: v for k, v in task.items() if k not in ("operands", "operators")}
        for prompt in ("Tính: 3 + 1.", "Tính nhẩm: 9 - 2 + 1.", "Điền dấu: 7 ... 9.", "3 + 1 = ?", "3 + 1 = ...",
                       "3 + 1 = □", "3 + … = 4", "... - 1 = 3", "Điền dấu: 7 □ 9.", "4 = 3 + ?", "? = 3 + 1",
                       "Tính: 3 + 1 =", "3 + 1 = [ ]", "9-2 = ?", "Điền dấu: 7 ○ 9.", "7□9", "7 ( ) 9", "7...9", "7 ⬜ 9",
                       "Điền dấu, 7 ... 9.", "3 + 1 = mấy?"):
            for changes in ({"kind": "observation", "answer": "Kết quả là năm."},
                            {"kind": "number", "value": 5, "answer": 5}, {"kind": "count", "value": 5, "answer": 5}):
                with self.subTest(prompt=prompt, kind=changes["kind"]):
                    self.sessions[19]["exit_task"] = dict(kept, prompt=prompt, **changes)
                    self.rejects("L020: PROMPT_KIND")
        for key in ({"kind": "place", "value": 15, "answer": [1, 5]},
                    {"kind": "order", "values": [9, 2], "answer": [2, 9]},
                    {"kind": "compare", "values": [3, 1], "answer": ">"},
                    {"kind": "clock", "hour": 5, "minute": 0, "answer": 5},
                    {"kind": "calendar", "date": "2026-12-26", "answer": {"weekday": 5, "day": 26}},
                    {"kind": "measurement", "positions_cm": [1, 6], "unit": "cm", "answer": 5}):
            for prompt in ("Tính: 3 + 1.", "3 + 1 = ?", "Điền dấu: 7 ... 9."):
                if key["kind"] == "compare" and "..." in prompt:
                    continue  # The kind that recomputes it.
                with self.subTest(kind=key["kind"], prompt=prompt):
                    self.sessions[19]["exit_task"] = dict(kept, prompt=prompt, **key)
                    errors = self.report()["errors"]
                    self.assertEqual(len(errors), 1, errors)
                    self.assertIn("L020: PROMPT_KIND", errors[0])
        self.sessions[19]["exit_task"] = dict(kept, prompt="Điền dấu: 7 ... 2.", kind="arithmetic",
                                              operands=[7, 2], operators=["+"], answer=9)
        self.rejects("L020: PROMPT_KIND")
        self.sessions[19]["exit_task"] = dict(kept, prompt="Điền dấu: 3 + 1 ... 5.", kind="compare",
                                              values=[4, 5], answer="<")
        self.assertEqual(self.report()["errors"], [])
        for prompt, operands, operators, result in (
                ("Điền + hoặc -: 3 ... 1 = 2.", [3, 1], ["-"], 2), ("Điền + hoặc -: 4 = 3 ... 1.", [3, 1], ["+"], 4),
                ("Điền + hoặc -: 5 ... 2 + 1 = 8.", [5, 2, 1], ["+", "+"], 8),
                ("Điền + hoặc -: 8 = 5 + 2 ... 1.", [5, 2, 1], ["+", "+"], 8)):
            with self.subTest(prompt=prompt):
                self.sessions[19]["exit_task"] = dict(kept, prompt=prompt, kind="arithmetic",
                                                      operands=operands, operators=operators, answer=result)
                self.assertNotIn("PROMPT_KIND", str(self.report()["errors"]))
                self.sessions[19]["exit_task"] = dict(kept, prompt=prompt, kind="compare", values=[3, 1], answer=">")
                self.rejects("L020: PROMPT_KIND")
        for prompt in ("Bạn viết 6 + 3 = 8. Chỉ chỗ sai.", "Tìm hình trong bài 1-2.", "Đếm tiếp: 0, 1, ..., 3.",
                       "Số nào lớn hơn 5? 3 hay 7?", "Viết tiếp: 0, 1, ...", "Viết số: 15 = ... chục và ... đơn vị.",
                       "Bạn sai ở đâu? – 2 bạn trả lời khác nhau.", "Đếm từ 1...10.", "Đếm tiếp: 1, 2, 3... 10.",
                       "Từ 1 ... 10 có mấy số?", "Đếm: 1,2,3...10.", "Viết tiếp: 1 2 3 ... 10",
                       "Đếm tiếp: 1; 2; 3 ... 10.", "Từ 1 – 10 có mấy số?", "Bạn viết 6 + 3 = tám. Chỉ chỗ sai."):
            with self.subTest(prompt=prompt):
                self.sessions[19]["exit_task"] = dict(kept, prompt=prompt, kind="observation", answer="Chỉ đúng chỗ.")
                self.assertEqual(self.report()["errors"], [])

    def test_missing_source_and_fabricated_effectiveness_fail(self):
        self.course["sources"][0]["locator"] = ""
        self.course["review"]["learning_effectiveness"] = "proven"
        self.rejects("SOURCE_LOCATOR")
        self.rejects("EFFECTIVENESS_CLAIM")

    def test_unknown_source_id_fails_with_registry_check(self):
        report = audit_bundle(self.course, self.sessions, self.profile, self.exams, known_sources=set())
        self.assertFalse(report["passed"])
        self.assertTrue(any("UNKNOWN_KNOWLEDGE_SOURCE" in e for e in report["errors"]))

    def test_malformed_shapes_are_diagnostics_not_success(self):
        for value in (None, "wrong", [None]):
            with self.subTest(value=value):
                course = copy.deepcopy(self.course)
                course["outcomes"] = value
                report = audit_bundle(course, self.sessions, self.profile, self.exams)
                self.assertFalse(report["passed"])

    def test_load_and_audit_are_read_only(self):
        def hashes():
            return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.folder.glob("*.yaml")}
        before = hashes()
        loaded = load_bundle(self.folder)
        audit_bundle(*loaded[:4])
        self.assertEqual(before, hashes())

    def test_duplicate_yaml_key_and_path_escape_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "course.yaml").write_text("id: a\nid: b\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_bundle(root)
            (root / "course.yaml").write_text("session_files: ['../outside.yaml']\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_bundle(root)


if __name__ == "__main__":
    unittest.main()
