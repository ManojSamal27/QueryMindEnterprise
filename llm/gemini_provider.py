
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from llm.base_provider import (
    BaseLLMProvider,
    LLMResponse
)


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class GeminiProvider(BaseLLMProvider):

    def __init__(self):

        self.api_key = os.getenv("GEMINI_API_KEY")

        self.model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

        if not self.api_key:

            raise ValueError(
                "GEMINI_API_KEY is not configured."
            )

        self.client = genai.Client(
            api_key=self.api_key
        )

    def generate(self, prompt: str) -> LLMResponse:

        if not prompt.strip():

            raise ValueError(
                "Prompt cannot be empty."
            )

        response = self.client.models.generate_content(

            model=self.model,

            contents=prompt,

            config=types.GenerateContentConfig(
                temperature=0.1
            )
        )

        if not response.text:

            raise RuntimeError(
                "Gemini returned no text response."
            )

        usage = response.usage_metadata

        input_tokens = (
            usage.prompt_token_count or 0
            if usage else 0
        )

        output_tokens = (
            usage.candidates_token_count or 0
            if usage else 0
        )

        total_tokens = (
            usage.total_token_count or 0
            if usage else 0
        )

        return LLMResponse(

            text=response.text.strip(),

            model=self.model,

            provider="gemini",

            input_tokens=input_tokens,

            output_tokens=output_tokens,

            total_tokens=total_tokens
        )


if __name__ == "__main__":

    print("QueryMind Enterprise - Gemini Provider")

    try:

        provider = GeminiProvider()

        print("\nModel:", provider.model)

        prompt = (
            "Explain Identity and Access Management "
            "in one simple sentence."
        )

        print("\nSending request to Gemini...")

        response = provider.generate(prompt)

        print("\nAI Response:")
        print(response.text)

        print("\nProvider:", response.provider)
        print("Model:", response.model)

        print("\nToken Usage:")

        print("Input Tokens:", response.input_tokens)

        print("Output Tokens:", response.output_tokens)

        print("Total Tokens:", response.total_tokens)

    except Exception as error:

        print("\nError:", error)
