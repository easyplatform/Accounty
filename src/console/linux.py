"""Local Linux-backed implementations for console execution services."""
from src.console.base.base import Console

from src.schema.console.console import ConsoleInput, ConsoleBatchResult, ConsoleResult

import pexpect
import uuid
import re


class LinuxConsole(Console):
    def __init__(self) -> None:
        self.shell = pexpect.spawn(
            "/bin/bash",
            args=["--noprofile", "--norc"],
            encoding="utf-8",
            timeout=30,
            echo=False,
            env={
                "TERM": "dumb",
                "PAGER": "cat",
                "PS1": "",
                "PROMPT_COMMAND": "",
            },
        )

        self._disable_prompt()

    def _init_console(self, console_input: ConsoleInput) -> ConsoleBatchResult:
        return self.run(console_input)

    def run(self, console_input: ConsoleInput) -> ConsoleBatchResult:
        return ConsoleBatchResult(
            results=[self._run_one(command) for command in console_input.commands]
        )

    def _run_one(self, command: str) -> ConsoleResult:
        marker = f"__AGENT_DONE_{uuid.uuid4().hex}__"

        wrapped_command = (
            f"{command}\n"
            f"__agent_exit_code=$?\n"
            f"printf '\\n{marker}:%s\\n' \"$__agent_exit_code\"\n"
        )

        try:
            self.shell.sendline(wrapped_command)
            self.shell.expect(rf"{marker}:(\d+)")

            raw_output = self.shell.before
            exit_code = int(self.shell.match.group(1))

            return ConsoleResult(
                command=command,
                output=self._clean_output(raw_output),
                exit_code=exit_code,
                timed_out=False,
            )

        except pexpect.TIMEOUT:
            return ConsoleResult(
                command=command,
                output=self._clean_output(self.shell.before or ""),
                exit_code=None,
                timed_out=True,
            )

    def _disable_prompt(self) -> None:
        marker = f"__AGENT_READY_{uuid.uuid4().hex}__"

        self.shell.sendline("export PS1=''")
        self.shell.sendline("export PROMPT_COMMAND=''")
        self.shell.sendline(f"printf '\\n{marker}\\n'")
        self.shell.expect_exact(marker)

        # Discard everything produced during shell startup / prompt setup.
        self.shell.before = ""

    def _clean_output(self, output: str) -> str:
        output = self._remove_ansi(output)

        lines = []

        for line in output.splitlines():
            line = line.strip()

            if not line:
                continue

            if "pydevd:" in line:
                continue

            if line in {"bash-5.3$", "$"}:
                continue

            line = re.sub(r"(^|\s)bash-\d+\.\d+\$\s*", "", line).strip()

            if line:
                lines.append(line)

        return "\n".join(lines)

    def _remove_ansi(self, text: str) -> str:
        ansi_pattern = re.compile(
            r"""
            \x1B
            (?:
                [@-Z\\-_]
                |
                \[
                [0-?]*
                [ -/]*
                [@-~]
                |
                \]
                .*?
                (?:\x07|\x1B\\)
            )
            """,
            re.VERBOSE,
        )

        return ansi_pattern.sub("", text)

    def close(self) -> None:
        self.shell.sendline("exit")
        self.shell.close()