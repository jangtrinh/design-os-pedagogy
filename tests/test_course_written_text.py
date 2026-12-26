"""Printed prompts and answers must agree with the keys; faults are constructed, not observed."""
import copy
import unittest
from pathlib import Path

from tools.course_support.audit import audit_bundle, load_bundle
from tools.course_support.written_text import check_practice, check_prompt

FOLDER = Path(__file__).resolve().parents[1] / "courses/vi-vn-grade-1-math"


class WrittenTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_bundle(FOLDER)

    def setUp(self):
        self.course, self.sessions, self.profile, self.exams, _ = copy.deepcopy(self.base)

    def report(self):
        return audit_bundle(self.course, self.sessions, self.profile, self.exams)

    def rejects(self, record, marker, name, **changes):
        original = dict(record)
        record.update(changes)
        report = self.report()
        record.clear()
        record.update(original)
        self.assertFalse(report["passed"], changes)
        self.assertTrue(any(e.startswith(f"{name}: {marker}") for e in report["errors"]), report["errors"])

    def test_exit_prompt_that_shows_other_numbers_than_its_key_fails(self):
        cases = [(20, "Tính: 3 + 2."), (32, "Tính: 3 + 1."), (31, "Có 5 que, bớt 2 que. Còn bao nhiêu?"),
                 (47, "Tính: 9 + 2 - 1."), (55, "Số 21 gồm mấy chục và mấy đơn vị?"),
                 (9, "Điền dấu thích hợp: 5 ... 3."), (16, "Xếp các số 9, 1, 3, 2 từ bé đến lớn."),
                 (88, "Đo dải giấy đặt từ vạch 0 đến vạch 9."),
                 (92, "Đồng hồ có kim phút chỉ 12, kim giờ chỉ 8. Mấy giờ?")]
        for period, prompt in cases:
            with self.subTest(period=period):
                self.rejects(self.sessions[period - 1]["exit_task"], "PROMPT_KEY", f"L{period:03}", prompt=prompt)

    def test_prompt_changed_without_its_operands_names_the_prompt_as_well_as_the_key(self):
        self.rejects(self.sessions[19]["exit_task"], "PROMPT_KEY", "L020", prompt="Tính: 3 + 2.", answer=5)

    def test_exam_prompt_and_scoring_criterion_must_match_the_key(self):
        item = self.exams["groups"][0]["items"][3]
        self.rejects(item, "PROMPT_KEY", "HK1-04", prompt="Tính: 3 + 6.")
        self.rejects(item, "CRITERION_KEY", "HK1-04", criterion="Kết quả 9.")
        self.rejects(self.exams["groups"][0]["items"][7], "FALSE_STATEMENT", "HK1-08", criterion="4 + 3 = 8.")

    def test_wrong_practice_answers_fail(self):
        for period, answer, marker in ((23, "5; 6.", "PRACTICE_KEY"), (23, "5.", "PRACTICE_KEY"),
                                       (81, "38.", "PRACTICE_KEY"), (23, [], "PRACTICE_TEXT"),
                                       (23, " ", "PRACTICE_TEXT"), (49, "7 - 3 = 5.", "FALSE_STATEMENT"),
                                       (59, "13 > 16; 11, 15, 19.", "FALSE_STATEMENT"),
                                       (24, "1 + 4 = 4 + 2.", "FALSE_STATEMENT")):
            with self.subTest(period=period, answer=answer):
                self.rejects(self.sessions[period - 1]["practice"], marker, f"L{period:03}/practice", answer=answer)

    def test_deliberate_mistakes_shown_to_children_are_not_reported(self):
        session = self.sessions[48]
        self.assertIn("5 + 2 = 8", session["teacher_model"])
        self.assertIn("6 + 3 = 8", session["exit_task"]["prompt"])
        self.assertIn("7 - 3 = 5", session["practice"]["prompt"])
        self.assertEqual(self.report()["errors"], [])

    def test_correct_wording_in_another_order_is_accepted(self):
        self.sessions[18]["exit_task"].update(prompt="Có 3 que xanh và 1 que đỏ. Có tất cả bao nhiêu?",
                                              operands=[1, 3], answer=4)
        self.sessions[19]["exit_task"].update(prompt="Tính: 1 + 3.")
        self.sessions[30]["exit_task"].update(prompt="Bớt 1 que khỏi 5 que. Còn bao nhiêu?")
        self.assertEqual(self.report()["errors"], [])
        self.rejects(self.sessions[31]["exit_task"], "PROMPT_KEY", "L032", prompt="Tính: 1 - 3.")

    def test_correct_text_with_other_numbers_or_words_is_not_a_false_alarm(self):
        exits = {19: "Lớp 1A có 2 que, thêm 2 que. Có tất cả bao nhiêu?",
                 20: "Câu 2. Tính: 3 + 1.", 31: "Có năm que, bớt 1 que. Còn bao nhiêu?",
                 9: "Câu 4. Điền dấu thích hợp: 3 ... 5.", 16: "Xếp 4 số 4, 1, 3, 2 từ bé đến lớn.",
                 55: "Số 12 gồm mấy chục và mấy đơn vị? (1 điểm)",
                 88: "Một đầu dải ở vạch 8, đầu kia ở vạch 0. Dải dài mấy xăng-ti-mét?"}
        for period, prompt in exits.items():
            self.sessions[period - 1]["exit_task"]["prompt"] = prompt
        self.sessions[23]["practice"]["answer"] = "1 + 4 = 4 + 1; 5 = 4 + 1; 6 > 4 + 1."
        self.sessions[24]["practice"].update(prompt="Tính 5 + 1; viết số 3.", answer="6; 3.")
        self.exams["groups"][0]["items"][5]["criterion"] = "Số 0 đứng đầu, rồi 2, 5, 8."
        self.assertEqual(self.report()["errors"], [])

    def test_longer_sums_and_typographic_minus_signs_are_read(self):
        self.sessions[44]["practice"].update(prompt="Tính 1 + 2 + 3 + 4.", answer="10.")
        self.sessions[31]["practice"].update(prompt="Tính 2 − 1, 3 – 2.", answer="1; 1.")
        self.assertEqual(self.report()["errors"], [])
        self.rejects(self.sessions[31]["practice"], "PRACTICE_KEY", "L032/practice", answer="1; 2.")

    def test_report_says_which_text_was_not_compared(self):
        written = self.report()["written_text"]
        self.assertEqual(written["prompts_compared"] + len(written["prompts_not_compared"]), 111)
        self.assertEqual(written["practice_answers_compared"] + len(written["practice_answers_not_compared"]), 105)
        self.assertGreaterEqual(written["prompts_compared"], 70)
        self.assertIn("L001", written["prompts_not_compared"])
        self.assertIn("L002/practice", written["practice_answers_not_compared"])


class ReadingRulesTests(unittest.TestCase):
    def practice(self, prompt, answer):
        errors, compared = check_practice({"prompt": prompt, "answer": answer})
        return [e.split(":")[0] for e in errors], compared

    def test_every_link_of_a_chained_statement_is_checked(self):
        for answer in ("11 < 15 < 13.", "9 > 5 > 7 > 1.", "1 + 4 = 4 + 1 = 6.", "7-3=5."):
            with self.subTest(answer=answer):
                self.assertEqual(self.practice("Xếp hoặc tính.", answer)[0], ["FALSE_STATEMENT"])
        for answer in ("11 < 13 < 15.", "4 + 2 + 3 = 6 + 3 = 9.", "... + 2 = 5."):
            with self.subTest(answer=answer):
                self.assertEqual(self.practice("Xếp hoặc tính.", answer)[0], [])

    def test_practice_results_are_paired_with_the_sums_they_answer(self):
        two = "Tính: 2 + 3, 4 + 1."
        for prompt, answer, expected in (
                (two, "2 + 3 = 5; 5.", ([], True)),
                (two, "4 + 1 = 5; 3 + 2 = 5.", ([], True)),
                (two, "2 + 3 = 5.", (["PRACTICE_KEY"], True)),
                (two, "2 + 3 = 5; 6.", (["PRACTICE_KEY"], True)),
                ("So 3 + 2 với 4.", "3 + 2 > 4.", ([], True)),
                ("Tính 12 + 3 - 1 và nêu bước đầu.", "13; 12 + 3 = 15.", (["PRACTICE_KEY"], True))):
            with self.subTest(prompt=prompt, answer=answer):
                self.assertEqual(self.practice(prompt, answer), expected)

    def test_answers_that_cannot_be_paired_are_listed_as_not_compared(self):
        for prompt, answer in (("Tính: 2 + 3.", "99 cái; 5."), ("Tính: 2 + 3, 4 + 1.", "5; 5 cm."),
                               ("Tính: 3 + 2.", "2 + 2 = 4."), ("Tính 12 + 3 - 1.", "12 + 3 = 15."),
                               ("Có năm quả, bớt hai quả.", "1 + 1 = 2."),
                               ("Đếm số hình tròn trong tranh; tính 5 + 1.", "3; 6.")):
            with self.subTest(prompt=prompt, answer=answer):
                self.assertEqual(self.practice(prompt, answer), ([], False))

    def test_results_mixed_with_other_answers_are_not_guessed(self):
        prompt = "Đếm số hình tròn trong tranh; tính 5 + 1."
        for answer in ("3; 5 + 1 = 6.", "6; đáp số 7."):
            with self.subTest(answer=answer):
                self.assertEqual(self.practice(prompt, answer), ([], False))

    def test_sums_beside_a_relation_sign_are_not_questions(self):
        for prompt, answer in (("Điền số thích hợp: 3 + 2 < ...", "6."), ("Điền số thích hợp: ... < 3 + 2.", "4.")):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.practice(prompt, answer), ([], False))
        for answer in ("5.", "2 + 3 = 5."):
            with self.subTest(answer=answer):
                self.assertEqual(self.practice("Mẫu: 1 + 4 = 4 + 1. Tính: 2 + 3.", answer), ([], True))

    def test_part_of_a_place_or_compare_prompt_is_not_taken_for_its_key(self):
        for task in ({"kind": "place", "value": 12, "prompt": "Viết số có chữ số 1 ở hàng chục và chữ số 2 ở hàng đơn vị."},
                     {"kind": "place", "value": 12, "prompt": "Chữ số 1 trong 12 chỉ mấy chục?"},
                     {"kind": "compare", "values": [5, 4], "prompt": "Điền dấu thích hợp: 2 + 3 ... 4."},
                     {"kind": "compare", "values": [4, 5], "prompt": "Điền dấu thích hợp: 4 ... 2 + 3."}):
            with self.subTest(task=task):
                self.assertEqual(check_prompt(task), ([], False))

    def test_ranges_dates_and_dashes_are_not_subtractions(self):
        for prompt in ("Ôn phạm vi 0–10: Tính 3 + 2.", "Bài 1-2: Tính 3 + 2.", "Ngày 15-3: Tính 3 + 2.",
                       "Tính 3 + 2 – dùng que tính."):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.practice(prompt, "5."), ([], True))
        task = {"kind": "arithmetic", "operands": [3, 2], "operators": ["+"], "answer": 5}
        self.assertEqual(check_prompt({**task, "prompt": "Phạm vi 0–10: Có 3 que, thêm 2 que."}), ([], True))

    def test_sums_with_an_unspaced_hyphen_are_not_read_in_part(self):
        for prompt in ("Tính 9-2+1.", "Tính 10 -3 - 2.", "Tính 9-2 + 1."):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.practice(prompt, "8."), ([], False))
        for prompt, operands, operators in (("Tính: 9-2+1.", [9, 2, 1], ["-", "+"]), ("Tính: 3-1.", [3, 1], ["+"]),
                                            ("Tính: 1-3.", [3, 1], ["-"])):
            with self.subTest(prompt=prompt, operators=operators):
                task = {"kind": "arithmetic", "operands": operands, "operators": operators, "prompt": prompt}
                self.assertEqual(check_prompt(task), ([], False))

    def test_correct_prompts_and_criteria_with_extra_numbers_are_accepted(self):
        for task in ({"kind": "order", "prompt": "Xếp các số 4, 1, 3, 2 từ lớn đến bé.", "answer": [4, 3, 2, 1]},
                     {"kind": "place", "value": 12, "prompt": "Trong số 12, chữ số 1 chỉ mấy chục?"},
                     {"kind": "place", "value": 12, "prompt": "Số 12 gồm mấy chục? Đọc số 12."},
                     {"kind": "arithmetic", "operands": [5, 2], "operators": ["-"], "answer": 3,
                      "prompt": "Có 5 quả, ăn 2 quả.", "criterion": "Số 5 trừ 2 bằng 3."}):
            with self.subTest(task=task):
                self.assertEqual(check_prompt(task), ([], True))


if __name__ == "__main__":
    unittest.main()
