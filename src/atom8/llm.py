import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
DEFAULT_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"


def ask_llm(
    system_prompt: str,
    user_prompt: str,
    model: str = DEFAULT_MODEL,
) -> str:
    """Send a prompt to NVIDIA NIM and return the model's text reply."""
    api_key = os.getenv("NVIDIA_API_KEY")
    if not api_key:
        raise ValueError("Missing NVIDIA_API_KEY in your .env file.")

    client = OpenAI(base_url=NIM_BASE_URL, api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )

    content = response.choices[0].message.content
    return content.strip() if content else ""


if __name__ == "__main__":
    reply = ask_llm(
        system_prompt="You are Atom8's core brain. Reply in 1 crisp sentence.",
        user_prompt="Confirm you are online.",
    )
    print(reply)
