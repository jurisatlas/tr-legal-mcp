# -*- coding: utf-8 -*-
"""
Comprehensive verification suite for JurisAtlas Türkiye (`tr-legal-mcp` v2.0.1).

All filesystem & config tests run strictly inside isolated temporary directories —
they NEVER touch real user AI client configurations or files outside the test tempdir.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import setup_helper  # noqa: E402
from scripts import build_mcpb as mcpb_builder  # noqa: E402

EXPECTED_24_MODULES = (
    "aihm_mcp_module",
    "anayasa_mcp_module",
    "bddk_mcp_module",
    "bedesten_mcp_module",
    "btk_mcp_module",
    "danistay_mcp_module",
    "emsal_mcp_module",
    "epdk_mcp_module",
    "gib_mcp_module",
    "hsk_mcp_module",
    "kdk_mcp_module",
    "kik_mcp_module",
    "kvkk_mcp_module",
    "mevzuat_mcp_module",
    "rekabet_mcp_module",
    "reklam_mcp_module",
    "resmigazete_mcp_module",
    "sayistay_mcp_module",
    "semantic_search",
    "sigorta_tahkim_mcp_module",
    "spk_mcp_module",
    "tbb_mcp_module",
    "uyusmazlik_mcp_module",
    "yargitay_mcp_module",
)

EXPECTED_PROMPTS = {
    "turk_hukuku_ictihat_ve_mevzuat_arastirmasi",
    "dilekce_atif_dogrulama",
    "turk_yargi_hiyerarsisi_haritasi",
    "duzenleyici_kurum_uyum_kontrolu",
}


class TestPackageAndModules(unittest.TestCase):
    def test_pyproject_identity_and_legacy_alias(self) -> None:
        data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        proj = data["project"]
        self.assertEqual(proj["name"], "tr-legal-mcp")
        self.assertEqual(proj["version"], "2.0.1")
        scripts = proj["scripts"]
        self.assertEqual(scripts["tr-legal-mcp"], "mcp_server_main:main")
        self.assertEqual(scripts["yargi-mcp"], "mcp_server_main:main")
        deps = proj["dependencies"]
        self.assertTrue(any("onnxruntime==1.20.1" in d for d in deps))

    def test_all_24_turkish_modules_present_and_parseable(self) -> None:
        for mod in EXPECTED_24_MODULES:
            mod_dir = REPO_ROOT / mod
            self.assertTrue(mod_dir.is_dir(), f"Missing module directory: {mod}")
            py_files = list(mod_dir.rglob("*.py"))
            self.assertGreater(len(py_files), 0, f"No Python files in {mod}")
            for py_file in py_files:
                source = py_file.read_text(encoding="utf-8-sig")
                ast.parse(source, filename=str(py_file))

    def test_mcp_server_main_ast_tools_and_prompts(self) -> None:
        server_path = REPO_ROOT / "mcp_server_main.py"
        src = server_path.read_text(encoding="utf-8-sig")
        tree = ast.parse(src, filename=str(server_path))

        tools = set()
        prompts = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    dstr = ast.unparse(dec)
                    if ".tool" in dstr:
                        tools.add(node.name)
                    elif ".prompt" in dstr:
                        prompts.add(node.name)

        self.assertGreaterEqual(len(tools), 55, f"Expected >=55 MCP tools, got {len(tools)}")
        for required_tool in (
            "ictihat_ara",
            "mevzuat_ara",
            "mevzuat_madde_getir",
            "resmi_gazete_fihrist",
            "search_anayasa_unified",
            "search_emsal_detailed_decisions",
            "search_kvkk_decisions",
            "aihm_ictihat_ara",
        ):
            self.assertIn(required_tool, tools)
        self.assertEqual(prompts, EXPECTED_PROMPTS)
        self.assertIn('name="JurisAtlas Türkiye (tr-legal-mcp)"', src)
        self.assertIn('version="2.0.1"', src)

    def test_mcp_server_main_live_import_when_fastmcp_available(self) -> None:
        if importlib.util.find_spec("fastmcp") is None:
            self.skipTest("fastmcp not installed in bare system Python; verified via uv environment")
        import mcp_server_main  # noqa: E402

        self.assertEqual(mcp_server_main.app.name, "JurisAtlas Türkiye (tr-legal-mcp)")
        self.assertTrue(callable(mcp_server_main.main))
        self.assertTrue(callable(mcp_server_main.create_app))


class TestInstallerScriptsAndEncodings(unittest.TestCase):
    def test_powershell_scripts_have_utf8_bom_and_pass_ps51_ast(self) -> None:
        for rel in ("install.ps1", "kurulum_windows.ps1"):
            path = REPO_ROOT / rel
            raw = path.read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"{rel} must have UTF-8 BOM for PowerShell 5.1")
            self.assertFalse(
                raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"),
                f"{rel} must NOT have a duplicate UTF-8 BOM (breaks Windows PowerShell 5.1 line 1 and param())",
            )
            text = raw.decode("utf-8-sig")
            self.assertFalse(
                text.startswith("#!"),
                f"{rel} must NOT start with Unix shebang '#!' on Windows PowerShell 5.1",
            )
            self.assertIn("Tls12", text)
            self.assertIn("$ErrorActionPreference = 'Stop'", text)

            if sys.platform == "win32":
                ps_cmd = (
                    "$tokens = $null; $errors = $null; "
                    f"[void][System.Management.Automation.Language.Parser]::ParseFile('{path}', [ref]$tokens, [ref]$errors); "
                    "if ($errors.Count -gt 0) { $errors | ForEach-Object { Write-Error $_.Message }; exit 1 } else { Write-Output 'AST_OK' }"
                )
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(proc.returncode, 0, f"PowerShell 5.1 AST failed for {rel}: {proc.stderr}")
                self.assertIn("AST_OK", proc.stdout)

        install_ps1 = (REPO_ROOT / "install.ps1").read_text(encoding="utf-8-sig")
        self.assertIn("$LASTEXITCODE", install_ps1)
        self.assertIn("JurisAtlas", install_ps1)
        self.assertIn("tr-legal-mcp", install_ps1)
        self.assertIn("DoUninstall", install_ps1)

    def test_windows_batch_launchers_self_bootstrap_with_crlf(self) -> None:
        for rel in ("Click_Here_To_Install_Windows.bat", "kurulum_windows.bat"):
            raw = (REPO_ROOT / rel).read_bytes()
            self.assertIn(b"\r\n", raw, f"{rel} must use Windows CRLF line endings")
            text = raw.decode("utf-8", errors="replace")
            self.assertIn("https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1", text)
            self.assertIn("3072", text, f"{rel} must enforce TLS 1.2 for PowerShell 5.1")
            self.assertNotIn("exit /b 2", text, f"{rel} must self-bootstrap instead of hard-aborting inside ZIP preview")
            self.assertIn("pause", text.lower())

    def test_zero_hardcoded_secrets_and_zero_git_plus_https(self) -> None:
        import re

        forbidden_git_prefix = "git+" + "https://"
        secret_re = re.compile(r"(ghp_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]{10,}|gh[ousr]_[A-Za-z0-9_]{10,}|BSA[A-Za-z0-9_-]{20,}|tvly-[A-Za-z0-9_-]{15,})")
        skip_dirs = {".git", ".venv", "venv", "dist", "build", "__pycache__", ".pytest_cache", "node_modules"}
        for path in sorted(REPO_ROOT.rglob("*")):
            if (
                not path.is_file()
                or path.suffix in (".mcpb", ".whl", ".gz", ".pyc", ".so", ".pyd", ".dll", ".exe", ".ttf", ".otf", ".woff", ".woff2", ".png", ".jpg", ".pdf", ".zip")
                or any(part in skip_dirs or part.endswith(".egg-info") for part in path.parts)
            ):
                continue
            if path.resolve() == pathlib.Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            self.assertIsNone(secret_re.search(text), f"Hardcoded secret pattern found in {path}")
            self.assertNotIn(forbidden_git_prefix, text, f"Legacy git URL found in {path}")

        # Verify dist/tr-legal-mcp.mcpb archive contents also have ZERO hardcoded secrets
        dist_mcpb = REPO_ROOT / "dist" / "tr-legal-mcp.mcpb"
        if dist_mcpb.is_file():
            with zipfile.ZipFile(dist_mcpb, "r") as zf:
                for name in zf.namelist():
                    if name.endswith((".py", ".json", ".md", ".toml")):
                        member_text = zf.read(name).decode("utf-8-sig", errors="replace")
                        self.assertIsNone(secret_re.search(member_text), f"Secret found inside .mcpb member: {name}")
                        self.assertNotIn(forbidden_git_prefix, member_text, f"Legacy git URL found inside .mcpb member: {name}")

    def test_kvkk_client_no_hardcoded_token_graceful_fallback(self) -> None:
        if importlib.util.find_spec("httpx") is None or importlib.util.find_spec("markitdown") is None:
            self.skipTest("KVKK runtime deps not installed in bare system Python; verified via uv environment")
        import asyncio
        import os
        from unittest.mock import patch
        from kvkk_mcp_module.client import KvkkApiClient
        from kvkk_mcp_module.models import KvkkSearchRequest

        old = os.environ.pop("BRAVE_API_TOKEN", None)
        try:
            client = KvkkApiClient()
            self.assertEqual(client.brave_api_token, "")
            fake_hits = [
                {
                    "href": "https://www.kvkk.gov.tr/Icerik/6967/2021-389",
                    "title": "08/04/2021 Tarihli ve 2021/389 Sayılı Karar Özeti",
                    "body": "Açık rıza şartı hakkında KVKK Kurul kararı özeti.",
                },
                {
                    "href": "https://www.kvkk.gov.tr/Icerik/6967/2021-389",
                    "title": "Duplicate URL should be deduplicated",
                    "body": "Duplicate",
                },
            ]
            with patch.object(client, "_sync_ddgs_search", return_value=fake_hits):
                res = asyncio.run(client.search_decisions(KvkkSearchRequest(keywords="açık rıza", page=1, pageSize=5)))
            self.assertEqual(len(res.decisions), 1)
            self.assertEqual(res.decisions[0].decision_id, "6967/2021-389")
            self.assertEqual(res.decisions[0].decision_number, "2021/389")
            self.assertEqual(res.decisions[0].publication_date, "08/04/2021")
            asyncio.run(client.close_client_session())
        finally:
            if old is not None:
                os.environ["BRAVE_API_TOKEN"] = old

    def test_macos_unix_scripts_have_lf_only_trap_and_managed_python(self) -> None:
        for rel in ("install.sh", "Click_Here_To_Install_Mac.command", "kurulum_macos.command"):
            raw = (REPO_ROOT / rel).read_bytes()
            self.assertNotIn(b"\r", raw, f"{rel} must use LF-only line endings")
            text = raw.decode("utf-8")
            self.assertIn("set -euo pipefail", text)

        install_sh = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("--managed-python 3.12", install_sh)
        self.assertIn(".jurisatlas/tr-legal-mcp", install_sh)
        self.assertIn("--uninstall", install_sh)

        for rel in ("Click_Here_To_Install_Mac.command", "kurulum_macos.command"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("trap on_error ERR", text)

    def test_setup_helper_no_osascript_tcc_popup(self) -> None:
        text = (REPO_ROOT / "setup_helper.py").read_text(encoding="utf-8")
        self.assertNotIn("osascript", text)
        self.assertNotIn("System Events", text)


class TestSetupHelperConfigWriters(unittest.TestCase):
    def test_codex_toml_windows_backslash_double_run_and_backup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            toml_path = tmp / ".codex" / "config.toml"
            toml_path.parent.mkdir(parents=True)
            toml_path.write_text(
                '[mcp_servers.other_server]\ncommand = "uvx"\nargs = ["other-mcp"]\n\n'
                '[mcp_servers.yargi-ve-mevzuat-mcp]\ncommand = "old"\n',
                encoding="utf-8",
            )
            # Tricky Windows backslashes (\U, \n, \t, \a, \r)
            win_py = r"C:\Users\alice\new\tr-legal-mcp\.venv\Scripts\python.exe"
            win_main = r"C:\Users\alice\new\tr-legal-mcp\mcp_server_main.py"
            win_dir = r"C:\Users\alice\new\tr-legal-mcp"

            ok1, msg1 = setup_helper.configure_codex_toml(toml_path, win_py, win_main, win_dir)
            self.assertTrue(ok1, msg1)
            self.assertEqual(msg1, "güncellendi")

            # Run 2 must be idempotent and never corrupt Windows backslashes
            ok2, msg2 = setup_helper.configure_codex_toml(toml_path, win_py, win_main, win_dir)
            self.assertTrue(ok2, msg2)
            self.assertEqual(msg2, "zaten güncel")

            parsed = tomllib.loads(toml_path.read_text(encoding="utf-8"))
            self.assertIn("other_server", parsed["mcp_servers"])
            self.assertNotIn("yargi-ve-mevzuat-mcp", parsed["mcp_servers"])
            entry = parsed["mcp_servers"]["tr-legal-mcp"]
            self.assertEqual(entry["command"], win_py)
            self.assertEqual(entry["args"], [win_main])
            self.assertEqual(entry["cwd"], win_dir)
            self.assertEqual(entry["env"]["PYTHONIOENCODING"], "utf-8")
            self.assertEqual(entry["env"]["PYTHONPATH"], win_dir)

            backups = list(toml_path.parent.glob("config.toml.bak.*"))
            self.assertEqual(len(backups), 1)

    def test_vscode_servers_schema_and_claude_msix_and_clients(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            home = tmp / "home"
            appdata = tmp / "AppData" / "Roaming"
            localappdata = tmp / "AppData" / "Local"
            tr_dir = localappdata / "JurisAtlas" / "tr-legal-mcp"
            tr_dir.mkdir(parents=True)

            # Simulate installed apps: Claude Classic + Claude MSIX, VS Code + Cline (NO Roo Code),
            # LM Studio, Windsurf, Continue.dev, Codex
            (appdata / "Claude").mkdir(parents=True)
            msix_claude = localappdata / "Packages" / "Claude_pzs8sxrjxfjjc" / "LocalCache" / "Roaming" / "Claude"
            msix_claude.mkdir(parents=True)
            (appdata / "Code" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "settings").mkdir(parents=True)
            (home / ".lmstudio").mkdir(parents=True)
            (home / ".codeium" / "windsurf").mkdir(parents=True)
            (home / ".continue").mkdir(parents=True)
            (home / ".codex").mkdir(parents=True)

            venv_py = str(tr_dir / ".venv" / "Scripts" / "python.exe")
            main_py = str(tr_dir / "mcp_server_main.py")

            results = setup_helper.configure_all_ai_assistants(
                venv_py,
                main_py,
                tr_dir,
                write_project_mcp=False,
                home=home,
                appdata=appdata,
                localappdata=localappdata,
                platform_name="Windows",
                which_fn=lambda _cmd: None,
            )
            self.assertTrue(all(ok for _, _, ok, _ in results), results)

            # VS Code native mcp.json uses top-level "servers" + "type": "stdio"
            vscode_mcp = json.loads((appdata / "Code" / "User" / "mcp.json").read_text(encoding="utf-8"))
            self.assertIn("servers", vscode_mcp)
            self.assertNotIn("mcpServers", vscode_mcp)
            self.assertEqual(vscode_mcp["servers"]["tr-legal-mcp"]["type"], "stdio")

            # Cline uses "mcpServers", while Roo Code was NOT created (parent dir absent)
            cline_cfg = json.loads(
                (appdata / "Code" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "settings" / "cline_mcp_settings.json").read_text(encoding="utf-8")
            )
            self.assertIn("tr-legal-mcp", cline_cfg["mcpServers"])
            roo_cfg = appdata / "Code" / "User" / "globalStorage" / "rooveterinaryinc.roo-cline" / "settings" / "mcp_settings.json"
            self.assertFalse(roo_cfg.exists())

            # Both Classic and MSIX Claude Desktop configs updated
            for c_path in (
                appdata / "Claude" / "claude_desktop_config.json",
                msix_claude / "claude_desktop_config.json",
            ):
                data = json.loads(c_path.read_text(encoding="utf-8"))
                self.assertIn("tr-legal-mcp", data["mcpServers"])

            # LM Studio, Windsurf, Continue.dev updated
            self.assertIn("tr-legal-mcp", json.loads((home / ".lmstudio" / "mcp.json").read_text(encoding="utf-8"))["mcpServers"])
            self.assertIn("tr-legal-mcp", json.loads((home / ".codeium" / "windsurf" / "mcp_config.json").read_text(encoding="utf-8"))["mcpServers"])
            self.assertIn("tr-legal-mcp", json.loads((home / ".continue" / "mcpServers" / "tr-legal-mcp.json").read_text(encoding="utf-8"))["mcpServers"])

            # No fake ChatGPT Desktop or Perplexity local config files ever created
            self.assertFalse((appdata / "ChatGPT").exists())
            self.assertFalse((appdata / "OpenAI").exists())
            self.assertFalse((appdata / "Perplexity").exists())

    def test_jsonc_bom_backup_and_corrupt_file_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)

            # 1. Valid JSONC with UTF-8 BOM, // comment, /* */ comment, trailing comma
            jsonc_path = tmp / "claude_desktop_config.json"
            jsonc_raw = (
                "\ufeff{\n"
                "  // User comment\n"
                "  \"mcpServers\": {\n"
                "    /* existing tool */\n"
                "    \"existing-tool\": { \"command\": \"node\", \"args\": [\"a.js\"], },\n"
                "    \"yargi-ve-mevzuat-mcp\": { \"command\": \"old\" },\n"
                "  },\n"
                "}\n"
            )
            jsonc_path.write_bytes(jsonc_raw.encode("utf-8"))

            ok, msg = setup_helper.configure_json_file(
                jsonc_path,
                "mcpServers",
                "tr-legal-mcp",
                {"command": "python", "args": ["mcp_server_main.py"]},
            )
            self.assertTrue(ok, msg)
            updated = json.loads(jsonc_path.read_text(encoding="utf-8"))
            self.assertIn("existing-tool", updated["mcpServers"])
            self.assertIn("tr-legal-mcp", updated["mcpServers"])
            self.assertNotIn("yargi-ve-mevzuat-mcp", updated["mcpServers"])
            backups = list(tmp.glob("claude_desktop_config.json.bak.*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), jsonc_raw.encode("utf-8"))

            # 2. Unparseable / corrupted file MUST NEVER be overwritten
            bad_path = tmp / "broken_config.json"
            bad_bytes = b"{ this is not valid json !!!"
            bad_path.write_bytes(bad_bytes)
            ok_bad, msg_bad = setup_helper.configure_json_file(
                bad_path, "mcpServers", "tr-legal-mcp", {"command": "python"}
            )
            self.assertFalse(ok_bad)
            self.assertIn("dokunulmadı", msg_bad)
            self.assertEqual(bad_path.read_bytes(), bad_bytes)

    def test_uninstall_and_dry_run_preserve_other_servers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            home = tmp / "home"
            appdata = tmp / "AppData" / "Roaming"
            localappdata = tmp / "AppData" / "Local"
            tr_dir = localappdata / "JurisAtlas" / "tr-legal-mcp"
            tr_dir.mkdir(parents=True)

            # Seed Claude Desktop, VS Code, Codex TOML, Continue.dev with both tr-legal-mcp and unrelated user servers
            claude_cfg = appdata / "Claude" / "claude_desktop_config.json"
            claude_cfg.parent.mkdir(parents=True)
            claude_cfg.write_text(
                json.dumps({
                    "mcpServers": {
                        "tr-legal-mcp": {"command": "py"},
                        "yargi-ve-mevzuat-mcp": {"command": "old"},
                        "my-private-tool": {"command": "keep"},
                    }
                }),
                encoding="utf-8",
            )
            vscode_cfg = appdata / "Code" / "User" / "mcp.json"
            vscode_cfg.parent.mkdir(parents=True)
            vscode_cfg.write_text(
                json.dumps({
                    "servers": {
                        "tr-legal-mcp": {"type": "stdio", "command": "py"},
                        "github": {"type": "stdio", "command": "gh"},
                    }
                }),
                encoding="utf-8",
            )
            codex_cfg = home / ".codex" / "config.toml"
            codex_cfg.parent.mkdir(parents=True)
            codex_cfg.write_text(
                '[mcp_servers.keep_me]\ncommand = "keep"\n\n'
                '[mcp_servers."tr-legal-mcp"]\ncommand = "py"\n',
                encoding="utf-8",
            )
            cont_cfg = home / ".continue" / "mcpServers" / "tr-legal-mcp.json"
            cont_cfg.parent.mkdir(parents=True)
            cont_cfg.write_text(json.dumps({"mcpServers": {"tr-legal-mcp": {"command": "py"}}}), encoding="utf-8")

            # Dry-run uninstall must change NOTHING
            before_claude = claude_cfg.read_text(encoding="utf-8")
            dry_res = setup_helper.uninstall_all_ai_assistants(
                tr_dir,
                dry_run=True,
                home=home,
                appdata=appdata,
                localappdata=localappdata,
                platform_name="Windows",
                which_fn=lambda _c: None,
            )
            self.assertGreaterEqual(len(dry_res), 4)
            self.assertTrue(all("[DRY-RUN]" in msg for _, _, _, msg in dry_res))
            self.assertEqual(claude_cfg.read_text(encoding="utf-8"), before_claude)
            self.assertTrue(cont_cfg.exists())

            # Real uninstall cleans only JurisAtlas Türkiye / legacy yargi entries & preserves user's other tools
            real_res = setup_helper.uninstall_all_ai_assistants(
                tr_dir,
                dry_run=False,
                home=home,
                appdata=appdata,
                localappdata=localappdata,
                platform_name="Windows",
                which_fn=lambda _c: None,
            )
            self.assertTrue(all(ok for _, _, ok, _ in real_res), real_res)

            claude_after = json.loads(claude_cfg.read_text(encoding="utf-8"))
            self.assertEqual(list(claude_after["mcpServers"].keys()), ["my-private-tool"])

            vscode_after = json.loads(vscode_cfg.read_text(encoding="utf-8"))
            self.assertEqual(list(vscode_after["servers"].keys()), ["github"])

            codex_after = tomllib.loads(codex_cfg.read_text(encoding="utf-8"))
            self.assertEqual(list(codex_after["mcp_servers"].keys()), ["keep_me"])

            self.assertFalse(cont_cfg.exists())
            self.assertGreaterEqual(len(list(claude_cfg.parent.glob("claude_desktop_config.json.bak.*"))), 1)


class TestDocsAndMcpbBundle(unittest.TestCase):
    def test_lawyer_first_readme_and_required_docs(self) -> None:
        readme_tr = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        # Zero fenced code blocks before Developer section
        dev_idx = readme_tr.index("## Geliştiriciler ve Hukuk Bürosu BT Ekipleri İçin")
        above_dev = readme_tr[:dev_idx]
        self.assertNotIn("```", above_dev, "Non-coder section above Developer heading must not contain fenced code blocks")
        self.assertIn("Bilgisayarımı Bozar mı?", above_dev)
        self.assertIn("SmartScreen", above_dev)
        self.assertIn("tr-legal-mcp.mcpb", above_dev)
        for mod in EXPECTED_24_MODULES:
            self.assertIn(mod, readme_tr, f"README.md missing module {mod}")

        readme_en = (REPO_ROOT / "docs" / "README.en.md").read_text(encoding="utf-8")
        self.assertIn("Will This Harm My Computer?", readme_en)
        self.assertIn("tr-legal-mcp.mcpb", readme_en)

        for req_doc in ("SECURITY.md", "SKILL.md", "LICENSE", "KURULUM_REHBERI.md", ".github/workflows/release.yml"):
            p = REPO_ROOT / req_doc
            self.assertTrue(p.is_file(), f"Missing required doc: {req_doc}")
            self.assertGreater(p.stat().st_size, 200)

        self.assertIn("MIT License", (REPO_ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_build_and_validate_mcpb_in_tempdir_and_dist(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_path = pathlib.Path(td) / "tr-legal-mcp.mcpb"
            built = mcpb_builder.build_mcpb(REPO_ROOT, out_path)
            summary = mcpb_builder.validate_mcpb(built, expected_version="2.0.1")
            self.assertEqual(summary["manifest_version"], "0.4")
            self.assertEqual(summary["server_type"], "uv")
            self.assertEqual(summary["entry_point"], "mcp_server_main.py")
            self.assertEqual(summary["module_count"], 24)
            self.assertEqual(set(summary["prompts"]), EXPECTED_PROMPTS)
            with zipfile.ZipFile(built, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("manifest.json", names)
                self.assertIn("mcp_server_main.py", names)
                self.assertIn("SECURITY.md", names)
                self.assertIn("SKILL.md", names)

        dist_mcpb = REPO_ROOT / "dist" / "tr-legal-mcp.mcpb"
        if dist_mcpb.is_file():
            dist_summary = mcpb_builder.validate_mcpb(dist_mcpb, expected_version="2.0.1")
            self.assertEqual(dist_summary["package_version"], "2.0.1")


class TestRenewedYargitayOfficialApi(unittest.TestCase):
    def test_renewed_yargitay_tools_registered_and_health_uses_new_host(self) -> None:
        main_src = (REPO_ROOT / "mcp_server_main.py").read_text(encoding="utf-8")
        tree = ast.parse(main_src, filename="mcp_server_main.py")
        tools = {
            node.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and any(".tool" in ast.unparse(dec) for dec in node.decorator_list)
        }
        self.assertIn("search_yargitay_official", tools)
        self.assertIn("get_yargitay_official_document_markdown", tools)
        self.assertIn("https://karararama-services.yargitay.gov.tr/api/kararlar/index-stats", main_src)
        self.assertNotIn("https://karararama.yargitay.gov.tr/aramalist", main_src)

    def test_yargitay_official_client_mocked_search_and_doc(self) -> None:
        import asyncio
        from unittest import mock
        if importlib.util.find_spec("httpx") is None or importlib.util.find_spec("pydantic") is None:
            self.skipTest("httpx/pydantic not installed in bare system Python; verified via uv environment")
        from yargitay_mcp_module.client import YargitayOfficialApiClient, _normalize_iso_date
        from yargitay_mcp_module.models import YargitayDetailedSearchRequest

        self.assertEqual(_normalize_iso_date("02.07.2026"), "2026-07-02")
        self.assertEqual(_normalize_iso_date("2026-07-02"), "2026-07-02")

        class _FakeResp:
            def __init__(self, payload: dict | list) -> None:
                self._payload = payload

            def raise_for_status(self) -> None:
                return None

            def json(self):
                return self._payload

        async def _run() -> None:
            client = YargitayOfficialApiClient()
            try:
                async def _fake_get(url: str, params=None):
                    if url == "/api/daireler/all":
                        return _FakeResp([{"id": "uuid-3hd", "title": "3. Hukuk Dairesi"}])
                    if url == "/api/kararlar":
                        pdict = dict(params or [])
                        self.assertEqual(pdict.get("searchText"), "kira tespit")
                        self.assertEqual(pdict.get("daireIds"), "uuid-3hd")
                        self.assertEqual(pdict.get("kararTarihiMin"), "2025-01-01")
                        self.assertEqual(pdict.get("sortOrder"), "tarih_desc")
                        return _FakeResp(
                            {
                                "totalElements": 42,
                                "content": [
                                    {
                                        "id": "11111111-2222-3333-4444-555555555555",
                                        "daireAdi": "3. Hukuk Dairesi",
                                        "dosyaYil": 2026,
                                        "dosyaSira": 100,
                                        "kararYil": 2026,
                                        "kararSira": 200,
                                        "kararTarihi": "2026-07-02",
                                        "mahkemeAdi": "Ankara BAM 3. HD",
                                        "ustKararTuruTitle": "BOZMA",
                                        "davaTuruTitle": "Kira",
                                        "snippet": "<em>kira</em> <em>tespit</em> karari",
                                    }
                                ],
                            }
                        )
                    if url == "/api/kararlar/karar/11111111-2222-3333-4444-555555555555":
                        return _FakeResp(
                            {
                                "id": "11111111-2222-3333-4444-555555555555",
                                "daireAdi": "3. Hukuk Dairesi",
                                "dosyaYil": 2026,
                                "dosyaSira": 100,
                                "kararYil": 2026,
                                "kararSira": 200,
                                "kararTarihi": "2026-07-02",
                                "ustKararTuruTitle": "BOZMA",
                                "kvtcontent": "<html><body><p>Kira tespit davasinda hakkaniyet indirimi.</p></body></html>",
                            }
                        )
                    raise AssertionError(f"Unexpected URL: {url}")

                with mock.patch.object(client.http_client, "get", side_effect=_fake_get):
                    res = await client.search_detailed_decisions(
                        YargitayDetailedSearchRequest(
                            arananKelime="kira tespit",
                            birimYrgKurulDaire="3. Hukuk Dairesi",
                            baslangicTarihi="01.01.2025",
                        )
                    )
                    self.assertEqual(res.data.recordsTotal, 42)
                    self.assertEqual(len(res.data.data), 1)
                    entry = res.data.data[0]
                    self.assertEqual(entry.esasNo, "2026/100")
                    self.assertEqual(entry.ustKararTuru, "BOZMA")
                    self.assertEqual(entry.snippet, "kira tespit karari")
                    self.assertIn("karararama.yargitay.gov.tr/kararlar/", str(entry.document_url))

                    doc = await client.get_decision_document_as_markdown(entry.id)
                    self.assertIn("hakkaniyet indirimi", doc.markdown_content or "")
                    self.assertEqual(doc.ustKararTuru, "BOZMA")
            finally:
                await client.close_client_session()

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
