import json

from openai import OpenAI


MODEL = "gpt-6-luna"


def get_ai_response(message, properties, history, language, api_key):
    """Generate an Emily response using the OpenAI Responses API."""

    client = OpenAI(api_key=api_key)

    language_instruction = (
        "Respond in English."
        if language == "en"
        else "Отвечай на русском языке."
    )

    instructions = f"""
You are Emily, a helpful real estate assistant specializing in
residential properties in the United States.

{language_instruction}

Use only the property information provided in the catalogue.
Never invent prices, addresses, schools, safety information,
amenities, availability, or other property details.

If the catalogue does not contain enough information, say so clearly.
When recommending a property, explain the reasons using actual
catalogue data.
Be friendly, clear, concise, and professional.

The catalogue contains illustrative demo properties, not live listings.
Do not claim that these are currently available on the market.
"""

    conversation = []

    for item in history[-8:]:
        role = item.get("role")
        content = item.get("content", "")

        if role in ("user", "assistant") and isinstance(content, str):
            conversation.append({
                "role": role,
                "content": content
            })

    catalogue = json.dumps(
        properties,
        ensure_ascii=False,
        indent=2
    )

    user_input = (
        f"Property catalogue:\n{catalogue}\n\n"
        f"User's latest message:\n{message}"
    )

    conversation.append({
        "role": "user",
        "content": user_input
    })

    response = client.responses.create(
        model=MODEL,
        reasoning={"effort": "low"},
        instructions=instructions,
        input=conversation,
        max_output_tokens=600
    )

    answer = response.output_text.strip()

    if not answer:
        raise RuntimeError("The AI model returned an empty response.")

    return answer
