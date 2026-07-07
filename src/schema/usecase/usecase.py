"""Schema models for use-case and wiki input descriptors."""

from typing import List

from pydantic import BaseModel


class UseCase(BaseModel):
    """Collection of file paths grouped by use-case artifact type."""

    validation: List[str]
    definition: List[str]
    code: List[str]
    site: str
    name: str


class Wiki(BaseModel):
    """Wiki input descriptor containing source file paths."""

    files: List[str]


class DevDef(BaseModel):
    """Development Definition only input for LLM per site and usecase"""

    definition: List[str]
    site: str
    usecase: str
