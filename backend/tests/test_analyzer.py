import unittest

from app.analyzer import match_job


class MatchJobTests(unittest.TestCase):
    def test_handles_inputs_without_tfidf_terms(self):
        result = match_job(
            "the and of to with in for on as by",
            "the and of to with in for on as by",
        )

        self.assertEqual(result["match_score"], 0)
        self.assertEqual(result["matching_skills"], [])
        self.assertEqual(result["missing_skills"], [])
        self.assertIn("No meaningful text terms", result["note"])

    def test_preserves_similarity_and_skill_matching(self):
        result = match_job(
            "Experienced Python developer building data tools",
            "Python developer building data tools",
        )

        self.assertGreater(result["match_score"], 0)
        self.assertEqual(result["matching_skills"], ["python"])
        self.assertEqual(result["skill_match_score"], 100)
        self.assertGreater(result["text_similarity"], 0)
        self.assertNotIn("No meaningful terms", result["note"])

    def test_job_match_score_accounts_for_missing_required_skills(self):
        result = match_job(
            "Experienced Python developer with SQL and Docker experience",
            "Python, SQL, Java and Kubernetes required",
        )

        self.assertEqual(result["matching_skills"], ["python", "sql"])
        self.assertEqual(result["missing_skills"], ["java", "kubernetes"])
        self.assertEqual(result["skill_match_score"], 50)
        self.assertLess(result["match_score"], 100)

    def test_unrelated_text_is_not_mistaken_for_empty_text(self):
        result = match_job("Python developer", "Database administrator")

        self.assertEqual(result["text_similarity"], 0)
        self.assertNotIn("No meaningful text terms", result["note"])
