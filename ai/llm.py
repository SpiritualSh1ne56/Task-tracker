import os
import re
import requests
from dotenv import load_dotenv
from configparser import ConfigParser


class LLM:
    BASE_URL = "https://openrouter.ai/api/v1"

    STOP_SEQUENCES = [
        "</assistant>",
        "<|im_end|>",
        "<|end_of_turn|>",
        "<|endoftext|>",
        "</s>",
    ]

    ARTIFACT_RE = re.compile(
        r"(\s*(</assistant>|<\|im_end\|>|<\|end_of_turn\|>|<\|endoftext\|>|</s>)\s*)+$",
        re.IGNORECASE,
    )

    def __init__(self, api_key: str = None, model: str = None, temperature: float = None):
        load_dotenv()

        config = ConfigParser()
        config_path = os.path.join(os.path.dirname(__file__), "config.ini")
        config.read(config_path)

        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("API key is required. Set OPENROUTER_API_KEY environment variable.")

        self.model = model or config.get("LLM", "model", fallback="openai/gpt-4o-mini")
        self.temperature = (
            temperature
            if temperature is not None
            else config.getfloat("LLM", "temperature", fallback=0.7)
        )

        system_prompt_path = os.path.join(os.path.dirname(__file__), "system_prompt.txt")
        if os.path.exists(system_prompt_path):
            with open(system_prompt_path, "r", encoding="utf-8") as f:
                self.default_system_prompt = f.read().strip()
        else:
            self.default_system_prompt = (
                "You are an assistant inside TaskTracker. "
                "Answer only the user's task-related question. "
                "Do not output XML/ChatML/control tokens such as </assistant>, <|im_end|>, or </s>."
            )

    def _clean_answer(self, text: str) -> str:
        if not text:
            return ""

        text = str(text).strip()

        # Hard cut if provider leaked assistant closing tag in the middle/end.
        for token in self.STOP_SEQUENCES:
            if token in text:
                text = text.split(token, 1)[0].rstrip()

        # Extra cleanup for repeated trailing artifacts.
        text = self.ARTIFACT_RE.sub("", text).strip()

        return text

    def invoke(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://tasktracker.fire-k.ru",
            "X-Title": "TaskTracker",
        }

        messages = []
        effective_system_prompt = system_prompt if system_prompt is not None else self.default_system_prompt

        if effective_system_prompt:
            messages.append({"role": "system", "content": effective_system_prompt})

        messages.append({"role": "user", "content": prompt})
        stop = kwargs.pop("stop", None)
        if stop is None:
            stop = self.STOP_SEQUENCES
        elif isinstance(stop, str):
            stop = [stop] + self.STOP_SEQUENCES
        else:
            stop = list(stop) + self.STOP_SEQUENCES

        data = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "stop": list(dict.fromkeys(stop)),  # dedupe, preserve order
            **kwargs,
        }

        response = requests.post(
            f"{self.BASE_URL}/chat/completions",
            headers=headers,
            json=data,
            timeout=60,
        )

        if not response.ok:
            raise RuntimeError(
                f"OpenRouter error {response.status_code}: {response.text[:1000]}"
            )

        result = response.json()

        try:
            content = result["choices"][0]["message"].get("content", "")
        except (KeyError, IndexError, TypeError) as e:
            raise RuntimeError(f"Unexpected OpenRouter response: {result}") from e

        return self._clean_answer(content)