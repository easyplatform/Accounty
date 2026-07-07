"""Base connector abstractions for LLM prompt construction and inference."""

from __future__ import annotations

import asyncio
import re
from functools import cached_property
from abc import ABC, abstractmethod
from typing import Any, Dict, Type, Generic, TypeVar, List

from pydantic import BaseModel

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from openai import APIStatusError

from langfuse.langchain import CallbackHandler
from langfuse import Langfuse, get_client

from src.schema.config.llm_config import BaseModelConfig
from src.schema.input.input import ChatRequest, MarkdownInput, ImageInput, CodeInput

CfgT = TypeVar("CfgT", bound=BaseModelConfig)


class Connector(ABC, Generic[CfgT]):
    """Base connector for building prompt chains and invoking chat models."""

    def __init__(self, cfg: CfgT):
        """Initialize the connector.

        Args:
            cfg: Model/provider configuration object.
        """
        self.cfg = cfg

    @cached_property
    def model(self) -> BaseChatModel:
        """Return a cached chat model instance.

        Returns:
            Configured chat model for this connector.
        """
        return self.init_model()

    @cached_property
    def callbacks(self) -> list:
        """Build callback handlers for model execution.

        Returns:
            Callback handlers passed to chain invocation.
        """
        callbacks = []

        if self.cfg.langfuse:
            Langfuse(
                public_key=self.cfg.langfuse.public_key.get_secret_value(),
                secret_key=self.cfg.langfuse.secret_key.get_secret_value(),
                host=self.cfg.langfuse.base_url,
            )

            self.langfuse = get_client()

            langfuse_handler = CallbackHandler()

            callbacks.append(langfuse_handler)

        return callbacks

    @abstractmethod
    def init_model(self) -> BaseChatModel:
        """Create and return a configured LangChain chat model.

        Returns:
            Provider-specific chat model instance.
        """
        raise NotImplementedError

    @staticmethod
    def _escape_template_text(
        text: str, allowed_variables: set[str] | None = None
    ) -> str:
        """Escape literal braces for LangChain prompt templates.

        Only placeholders matching names in ``allowed_variables`` are kept as
        template fields. Every other brace is treated as literal content.
        """
        if not text:
            return text

        allowed_variables = allowed_variables or set()
        protected_fields: dict[str, str] = {}

        def protect_field(match: re.Match[str]) -> str:
            field = match.group(1)
            if field not in allowed_variables:
                return match.group(0)

            token = f"__PROMPT_FIELD_{len(protected_fields)}__"
            protected_fields[token] = match.group(0)
            return token

        escaped = re.sub(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", protect_field, text)
        escaped = escaped.replace("{", "{{").replace("}", "}}")

        for token, field in protected_fields.items():
            escaped = escaped.replace(token, field)

        return escaped

    def _get_b64_input(self, image: ImageInput) -> List[Dict[str, Any]]:
        human: List[Dict[str, Any]] = []

    def _get_code_input(self, code: CodeInput, idx: int) -> List[Dict[str, Any]]:
        human: List[Dict[str, Any]] = []

        ref = code.reference or f"code_{idx}"
        language = (code.language or "text").strip().lower()

        human.append(
            {
                "type": "text",
                "text": self._escape_template_text(
                    (
                        f"## Code\nReference: `{ref}`\n"
                        f"```{language}\n{code.code}\n```\n"
                        "--------------------------------------------------\n"
                    )
                ),
            }
        )

        return human

    def _get_image_input(self, img: ImageInput, idx: int) -> List[Dict[str, Any]]:
        human: List[Dict[str, Any]] = []

        ref = img.reference or f"img_{idx}"

        image_url = img.b64
        if img.b64 and not img.b64.startswith("data:"):
            image_url = f"data:image/png;base64,{img.b64}"

        human.append(
            {
                "type": "text",
                "text": self._escape_template_text(f"## Image\nReference: `{ref}`"),
            }
        )
        human.append({"type": "image_url", "image_url": image_url})
        human.append(
            {
                "type": "text",
                "text": self._escape_template_text(
                    f"(The previous image is `{ref}`.)\n--------------------------------------------------\n"
                ),
            }
        )

        return human

    def _get_markdown_input(self, md: MarkdownInput, idx: int) -> List[Dict[str, Any]]:
        human: List[Dict[str, Any]] = []

        if md.reference:
            human.append(
                {
                    "type": "text",
                    "text": self._escape_template_text(f"## Markdown ({md.reference})"),
                }
            )
        else:
            human.append({"type": "text", "text": f"## Markdown (item #{idx})"})

        refs: List[str] = []
        for i, img in enumerate(md.images or [], start=1):
            refs.append(f"- {img.reference}: Image #{i}")

        if refs:
            human.append(
                {
                    "type": "text",
                    "text": self._escape_template_text(
                        "### Image references (use these references when discussing the images):\n"
                        + "\n".join(refs)
                        + "\n"
                    ),
                }
            )

        for i, img in enumerate(md.images or [], start=1):
            ref = img.reference or f"md_{idx}_img_{i}"

            image_url = img.b64
            if img.b64 and not img.b64.startswith("data:"):
                image_url = f"data:image/png;base64,{img.b64}"

            human.append({"type": "image_url", "image_url": image_url})
            human.append(
                {
                    "type": "text",
                    "text": self._escape_template_text(
                        f"(The previous image is `{ref}`.)"
                    ),
                }
            )

        if md.text:
            human.append(
                {
                    "type": "text",
                    "text": self._escape_template_text(
                        f"### Markdown Text\n{md.text}\n--------------------------------------------------\n"
                    ),
                }
            )

        return human

    def _get_prompt(self, prompt: ChatRequest) -> ChatPromptTemplate:
        """Build a prompt template from system text, user prompt, and inputs.

        Args:
            prompt: Full chat request including system prompt, user prompt, and inputs.

        Returns:
            Prompt template ready for partial formatting.
        """
        format_block = "\n\nFORMAT INSTRUCTIONS:\n{format_instructions}"

        human: List[Dict[str, Any]] = []

        human.append({"type": "text", "text": f"# User Prompt\n{prompt.prompt}"})
        human.append(
            {"type": "text", "text": f"# Output Format Instructions\n{format_block}"}
        )

        if len(prompt.input) > 0:

            human.append(
                {
                    "type": "text",
                    "text": "\n--------------------------------------------------\n# Input",
                }
            )

            for idx, item in enumerate(prompt.input or [], start=1):
                match item:

                    case MarkdownInput():

                        human.extend(self._get_markdown_input(md=item, idx=idx))

                    case ImageInput():

                        human.extend(self._get_image_input(img=item, idx=idx))

                    case CodeInput():

                        human.extend(self._get_code_input(code=item, idx=idx))

                    case _:
                        raise NotImplementedError(
                            f"Unsupported input type: {type(item)!r}"
                        )

        return ChatPromptTemplate.from_messages(
            [
                ("system", prompt.system),
                ("human", human),
            ]
        )

    def _runnable(
        self, json_output_schema: Type[BaseModel], prompt_schema: ChatRequest
    ) -> Runnable:
        """Build a runnable chain for prompt formatting and JSON parsing.

        Args:
            json_output_schema: Pydantic model used to parse model output.
            prompt_schema: Input request used to construct the prompt.

        Returns:
            Runnable chain composed of prompt, model, and parser.
        """
        parser = JsonOutputParser(pydantic_object=json_output_schema)
        fmt = parser.get_format_instructions()

        prompt = self._get_prompt(prompt=prompt_schema).partial(format_instructions=fmt)

        return prompt | self.model | parser

    def inference(
        self, input: Type[ChatRequest], output: Type[BaseModel]
    ) -> BaseModel | dict:
        """Run inference for a chat request.

        Args:
            input: Chat request object with prompt, inputs, and optional runtime params.
            output: Pydantic schema describing the expected JSON response.

        Returns:
            Parsed model response.
        """
        chain = self._runnable(json_output_schema=output, prompt_schema=input)
        llm_params = input.params or {}

        return chain.invoke(input=llm_params, config={"callbacks": self.callbacks})

    async def ainference(
        self, input: ChatRequest, output: Type[BaseModel]
    ) -> BaseModel | dict:
        """Run async inference for a chat request.

        Args:
            input: Chat request object with prompt, inputs, and optional runtime params.
            output: Pydantic schema describing the expected JSON response.

        Returns:
            Parsed model response.
        """
        chain = self._runnable(json_output_schema=output, prompt_schema=input)
        llm_params = input.params or {}

        return await chain.ainvoke(
            input=llm_params,
            config={"callbacks": self.callbacks},
        )
