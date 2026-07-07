"""Schema models for workspace file writes and command execution."""

from __future__ import annotations

from pydantic import BaseModel, Field

class ConsoleInput(BaseModel):
    commands: list[str] = Field(
        default_factory=list,
        description=(
            "Ordered list of console commands required for the Environment "
            "Preparation step of the current implementation task. Commands must be "
            "safe to run with normal user rights on a client. The list may be "
            "empty if no preparation is required or if the environment is already "
            "prepared. Each command should be a single executable shell command, "
            "focused on setup or verification only, such as activating a Conda "
            "environment, checking the Python version, installing required packages, "
            "creating required directories, validating Docker Compose configuration, "
            "or verifying tool availability. Commands must not implement application "
            "logic, create test scripts, execute tests, or perform destructive system "
            "changes unless explicitly required by the implementation task."
        ),
    )


class ConsoleResult(BaseModel):
    command: str
    output: str
    exit_code: int | None = None
    timed_out: bool = False


class ConsoleBatchResult(BaseModel):
    results: list[ConsoleResult]

class TextFileInput(BaseModel):
    filename: str
    content: str


class TextFileBatchInput(BaseModel):
    files: list[TextFileInput]


class TextFileWriteResult(BaseModel):
    filename: str
    path: str
    bytes_written: int


class TextFileBatchWriteResult(BaseModel):
    results: list[TextFileWriteResult]
