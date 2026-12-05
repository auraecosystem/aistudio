import tempfile
import unittest
from pathlib import Path

from lmlm_nexus import build_request, load_system_instruction


class SystemInstructionTests(unittest.TestCase):
    def test_loads_non_empty_instruction(self):
        content = load_system_instruction()
        self.assertIn("LMLM Nexus", content)
        self.assertIn("Gemini", content)

    def test_rejects_missing_instruction_file(self):
        with self.assertRaises(RuntimeError):
            load_system_instruction(Path("/path/that/does/not/exist.md"))


class RequestTests(unittest.TestCase):
    def test_builds_hydrogen_interaction_request(self):
        request = build_request(
            "  Explain LMLM.  ",
            model="gemini-4-hydrogen",
            thinking_level="high",
            max_output_tokens=4096,
            system_instruction="System rules",
        )
        self.assertEqual(request["model"], "gemini-4-hydrogen")
        self.assertEqual(request["input"], "Explain LMLM.")
        self.assertEqual(request["generation_config"]["max_output_tokens"], 4096)
        self.assertEqual(request["generation_config"]["thinking_level"], "high")
        self.assertEqual(
            [tool["type"] for tool in request["tools"]],
            ["code_execution", "google_search", "url_context"],
        )

    def test_can_disable_tools(self):
        request = build_request(
            "test",
            model="gemini-4-hydrogen",
            thinking_level="medium",
            max_output_tokens=100,
            system_instruction="rules",
            enable_tools=False,
        )
        self.assertNotIn("tools", request)

    def test_rejects_empty_prompt(self):
        with self.assertRaises(ValueError):
            build_request(
                " ",
                model="gemini-4-hydrogen",
                thinking_level="high",
                max_output_tokens=100,
                system_instruction="rules",
            )

    def test_rejects_invalid_thinking_level(self):
        with self.assertRaises(ValueError):
            build_request(
                "test",
                model="gemini-4-hydrogen",
                thinking_level="minimal",
                max_output_tokens=100,
                system_instruction="rules",
            )

    def test_rejects_output_limit_above_single_segment_limit(self):
        with self.assertRaises(ValueError):
            build_request(
                "test",
                model="gemini-4-hydrogen",
                thinking_level="high",
                max_output_tokens=65537,
                system_instruction="rules",
            )


if __name__ == "__main__":
    unittest.main()
