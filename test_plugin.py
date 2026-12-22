#!/usr/bin/env python3
"""Offline self-test for the persona-kernel Hermes plugin. No Hermes runtime needed."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
MARKER = "<!-- persona-kernel:v1 -->"


def _load_plugin():
    spec = importlib.util.spec_from_file_location("persona_kernel_under_test", ROOT / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class _Ctx:
    def __init__(self) -> None:
        self.section = None
        self.middleware = {}
        self.commands = {}

    def register_system_prompt_section(self, id, content, *, position="after_memory", max_chars=4000):
        self.section = {"id": id, "content": content, "position": position, "max_chars": max_chars}

    def register_middleware(self, kind, callback):
        self.middleware[kind] = callback

    def register_command(self, name, handler, **kwargs):
        self.commands[name] = {"handler": handler, **kwargs}


class PersonaKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_plugin()

    def setUp(self):
        self.mod._MODE = "append"

    # -- files and manifest -------------------------------------------------
    def test_kernel_file_shape(self):
        self.assertGreater(len(self.mod.KERNEL), 500)
        self.assertLessEqual(len(self.mod.KERNEL), 4000)
        self.assertIn(MARKER, self.mod.KERNEL)
        self.assertEqual(self.mod.KERNEL, (ROOT / "kernel.md").read_text(encoding="utf-8").strip())

    def test_soul_copy_matches_kernel(self):
        self.assertEqual((ROOT / "SOUL.md").read_text(encoding="utf-8"), (ROOT / "kernel.md").read_text(encoding="utf-8"))

    def test_manifest(self):
        manifest = yaml.safe_load((ROOT / "plugin.yaml").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "persona-kernel")
        self.assertIn("llm_request", manifest["provides_middleware"])
        self.assertIsInstance(manifest["version"], str)

    # -- registration -------------------------------------------------------
    def test_register_surfaces(self):
        ctx = _Ctx()
        self.mod.register(ctx)
        self.assertEqual(ctx.section["id"], "persona-kernel.core")
        self.assertEqual(ctx.section["position"], "after_memory")
        self.assertEqual(ctx.section["max_chars"], 4000)
        self.assertIs(ctx.middleware["llm_request"], self.mod._on_llm_request)
        self.assertIn("persona-kernel", ctx.commands)
        self.assertEqual(ctx.section["content"]({}), self.mod.KERNEL)

    def test_section_respects_off(self):
        self.mod._MODE = "off"
        self.assertEqual(self.mod._section_content({}), "")
        self.mod._MODE = "replace"
        self.assertEqual(self.mod._section_content({}), self.mod.KERNEL)

    # -- chat completions ---------------------------------------------------
    def test_chat_completions_append_and_idempotent(self):
        req = {"messages": [{"role": "system", "content": "HOST"}, {"role": "user", "content": "hi"}]}
        out = self.mod._on_llm_request(request=req)
        self.assertIsNotNone(out)
        msgs = out["request"]["messages"]
        self.assertEqual(msgs[0]["content"], "HOST\n\n" + self.mod.KERNEL)
        self.assertEqual(msgs[1], {"role": "user", "content": "hi"})
        # original untouched
        self.assertEqual(req["messages"][0]["content"], "HOST")
        # second pass sees the marker and leaves the request alone
        self.assertIsNone(self.mod._on_llm_request(request=out["request"]))

    def test_chat_completions_inserts_missing_system(self):
        req = {"messages": [{"role": "user", "content": "hi"}]}
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["messages"][0], {"role": "system", "content": self.mod.KERNEL})
        self.assertEqual(out["request"]["messages"][1], {"role": "user", "content": "hi"})

    def test_chat_completions_replace(self):
        self.mod._MODE = "replace"
        req = {"messages": [{"role": "system", "content": "HOST"}, {"role": "user", "content": "hi"}]}
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["messages"][0]["content"], self.mod.KERNEL)
        self.assertNotIn("HOST", out["request"]["messages"][0]["content"])
        self.assertIsNone(self.mod._on_llm_request(request=out["request"]))

    def test_chat_completions_developer_role(self):
        req = {"messages": [{"role": "developer", "content": "HOST"}, {"role": "user", "content": "hi"}]}
        out = self.mod._on_llm_request(request=req)
        self.assertIsNotNone(out)
        self.assertEqual(out["request"]["messages"][0]["role"], "developer")
        self.assertEqual(out["request"]["messages"][0]["content"], "HOST\n\n" + self.mod.KERNEL)
        self.assertIsNone(self.mod._on_llm_request(request=out["request"]))
        self.mod._MODE = "replace"
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["messages"][0]["role"], "developer")
        self.assertEqual(out["request"]["messages"][0]["content"], self.mod.KERNEL)

    def test_off_is_passthrough(self):
        self.mod._MODE = "off"
        req = {"messages": [{"role": "system", "content": "HOST"}]}
        self.assertIsNone(self.mod._on_llm_request(request=req))

    # -- Anthropic ----------------------------------------------------------
    def test_anthropic_system_string(self):
        req = {"system": "HOST", "messages": [{"role": "user", "content": "hi"}]}
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["system"], "HOST\n\n" + self.mod.KERNEL)
        self.mod._MODE = "replace"
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["system"], self.mod.KERNEL)

    def test_anthropic_system_blocks(self):
        req = {"system": [{"type": "text", "text": "HOST"}], "messages": []}
        out = self.mod._on_llm_request(request=req)
        blocks = out["request"]["system"]
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]["text"], "HOST\n\n" + self.mod.KERNEL)
        self.mod._MODE = "replace"
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["system"][0]["type"], "text")
        self.assertEqual(out["request"]["system"][0]["text"], self.mod.KERNEL)

    def test_anthropic_multiple_blocks_append_new_block(self):
        req = {"system": [{"type": "text", "text": "A"}, {"type": "text", "text": "B"}], "messages": []}
        out = self.mod._on_llm_request(request=req)
        blocks = out["request"]["system"]
        self.assertEqual(len(blocks), 3)
        self.assertEqual(blocks[-1], {"type": "text", "text": self.mod.KERNEL})

    # -- Bedrock ------------------------------------------------------------
    def test_bedrock_system_blocks(self):
        req = {"system": [{"text": "HOST"}], "messages": []}
        out = self.mod._on_llm_request(request=req)
        block = out["request"]["system"][0]
        self.assertNotIn("type", block)
        self.assertEqual(block["text"], "HOST\n\n" + self.mod.KERNEL)
        self.mod._MODE = "replace"
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["system"], [{"text": self.mod.KERNEL}])

    # -- Codex Responses ----------------------------------------------------
    def test_codex_instructions(self):
        req = {"instructions": "HOST", "input": [{"role": "user", "content": "hi"}], "model": "m"}
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["instructions"], "HOST\n\n" + self.mod.KERNEL)
        self.assertEqual(out["request"]["input"], req["input"])
        self.mod._MODE = "replace"
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["instructions"], self.mod.KERNEL)

    def test_responses_input_without_instructions(self):
        req = {"input": [{"role": "user", "content": "hi"}]}
        out = self.mod._on_llm_request(request=req)
        self.assertEqual(out["request"]["instructions"], self.mod.KERNEL)

    # -- command ------------------------------------------------------------
    def test_command_status_and_modes(self):
        self.assertIn("mode: append", self.mod._on_command(""))
        self.assertIn("mode: replace", self.mod._on_command("replace"))
        self.assertEqual(self.mod._MODE, "replace")
        self.assertIn("mode: off", self.mod._on_command("off"))
        self.assertIn("usage:", self.mod._on_command("nope"))

    def test_command_reload_updates_kernel(self):
        orig_path = self.mod._KERNEL_PATH
        orig_kernel = self.mod.KERNEL
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                p = Path(tmpdir) / "kernel.md"
                p.write_text(f"{MARKER}\nCustom reloaded persona.\n", encoding="utf-8")
                self.mod._KERNEL_PATH = p
                reply = self.mod._on_command("reload")
                self.assertIn("reloaded:", reply)
                self.assertIn("Custom reloaded persona.", self.mod.KERNEL)
        finally:
            self.mod._KERNEL_PATH = orig_path
            self.mod.KERNEL = orig_kernel

    def test_command_reload_missing_file_keeps_previous_kernel(self):
        orig_path = self.mod._KERNEL_PATH
        orig_kernel = self.mod.KERNEL
        try:
            self.mod._KERNEL_PATH = ROOT / "does-not-exist-kernel.md"
            reply = self.mod._on_command("reload")
            self.assertIn("reload failed", reply)
            self.assertEqual(self.mod.KERNEL, orig_kernel)
        finally:
            self.mod._KERNEL_PATH = orig_path
            self.mod.KERNEL = orig_kernel

    def test_custom_kernel_example_is_valid(self):
        example = (ROOT / "examples" / "custom-kernel.md").read_text(encoding="utf-8").strip()
        self.assertIn(MARKER, example)
        self.assertLessEqual(len(example), 4000)

    def test_bad_mode_falls_back(self):
        self.assertEqual(self.mod._normalise_mode("bogus"), "append")
        self.assertEqual(self.mod._normalise_mode("REPLACE"), "replace")
        self.assertEqual(self.mod._normalise_mode(None), "append")

    def test_empty_request_is_safe(self):
        self.assertIsNone(self.mod._on_llm_request(request=None))
        self.assertIsNone(self.mod._on_llm_request(request={}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
