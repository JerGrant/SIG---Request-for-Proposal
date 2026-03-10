from pathlib import Path
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def load_prompt(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def get_api_key() -> str:
    return os.getenv("OPENAI_API_KEY", "").strip()


def get_model() -> str:
    return os.getenv("OPENAI_MODEL", "gpt-5.4").strip()


def get_client() -> OpenAI:
    api_key = get_api_key()
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY was not found. Add it to your .env file before running AI generation."
        )
    return OpenAI(api_key=api_key)


def generate_first_pass_draft(
    question: str,
    service_area: str,
    institution_type: str,
    sources_text: str,
) -> str:
    client = get_client()
    prompt_template = load_prompt("prompts/response_prompt.txt")

    filled_prompt = prompt_template.format(
        question=question,
        service_area=service_area,
        institution_type=institution_type,
        sources=sources_text,
    )

    response = client.responses.create(
        model=get_model(),
        input=filled_prompt,
    )

    output_text = getattr(response, "output_text", "")
    if not output_text:
        raise ValueError("The model returned an empty draft response.")

    return output_text.strip()


def generate_risk_review(draft: str) -> str:
    client = get_client()
    prompt_template = load_prompt("prompts/risk_prompt.txt")

    filled_prompt = prompt_template.format(draft=draft)

    response = client.responses.create(
        model=get_model(),
        input=filled_prompt,
    )

    output_text = getattr(response, "output_text", "")
    if not output_text:
        raise ValueError("The model returned an empty risk review.")

    return output_text.strip()


def generate_safer_client_ready_draft(
    question: str,
    service_area: str,
    institution_type: str,
    sources_text: str,
    draft: str,
    risk_review: str,
) -> str:
    client = get_client()
    prompt_template = load_prompt("prompts/revision_prompt.txt")

    filled_prompt = prompt_template.format(
        question=question,
        service_area=service_area,
        institution_type=institution_type,
        sources=sources_text,
        draft=draft,
        risk_review=risk_review,
    )

    response = client.responses.create(
        model=get_model(),
        input=filled_prompt,
    )

    output_text = getattr(response, "output_text", "")
    if not output_text:
        raise ValueError("The model returned an empty safer client-ready draft.")

    return output_text.strip()


def generate_business_summary(
    question: str,
    sources_text: str,
    draft: str,
    confidence: str,
) -> str:
    client = get_client()
    summary_prompt = load_prompt("prompts/summary_prompt.txt")

    summary_input = f"""
{summary_prompt}

User Question:
{question}

Sources Used:
{sources_text}

Draft Response:
{draft}

Confidence Level:
{confidence}
""".strip()

    response = client.responses.create(
        model=get_model(),
        input=summary_input,
    )

    output_text = getattr(response, "output_text", "")
    if not output_text:
        raise ValueError("The model returned an empty business summary.")

    return output_text.strip()