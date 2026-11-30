"""
Unit tests for the GPX Adventure & Story Tutorial Engine.
"""

import unittest
from compiler.tutorial import GPXAdventureTutorial, QUESTS


class TestGPXAdventureTutorial(unittest.TestCase):
    def setUp(self):
        self.adv = GPXAdventureTutorial()

    def test_all_chapter_solutions_pass_validation(self):
        for q in QUESTS:
            success, msg = self.adv._evaluate_submission(q, q.solution)
            self.assertTrue(success, f"Chapter {q.chapter_num} ({q.title}) failed with: {msg}")

    def test_chapter_1_incorrect_fails(self):
        q = QUESTS[0]
        bad_code = "let energy: int = 50;\nprint(energy);"
        success, msg = self.adv._evaluate_submission(q, bad_code)
        self.assertFalse(success)

    def test_chapter_2_incorrect_fails(self):
        q = QUESTS[1]
        bad_code = "let key: int = 99;\nlet access_granted: bool = false;"
        success, msg = self.adv._evaluate_submission(q, bad_code)
        self.assertFalse(success)

    def test_progress_persistence(self):
        self.adv.current_chapter = 3
        self.adv.total_xp = 450
        self.adv.completed_chapters = {1, 2}
        self.adv.save_progress()

        new_adv = GPXAdventureTutorial()
        self.assertEqual(new_adv.current_chapter, 3)
        self.assertEqual(new_adv.total_xp, 450)
        self.assertIn(1, new_adv.completed_chapters)
        self.assertIn(2, new_adv.completed_chapters)


if __name__ == "__main__":
    unittest.main()
