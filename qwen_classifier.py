import json
from openai import OpenAI
from config import settings

client = OpenAI(
    base_url=settings.qwen_base_url,
    api_key=settings.qwen_api_key,
)


def classify_question(question: str):

    client = OpenAI(
        base_url=settings.qwen_base_url,
        api_key=settings.qwen_api_key,
    )
    
    prompt = f"""
    /no_think
You are an analytics classifier.

Classify the following question into EXACTLY one category:

1. Descriptive
2. Diagnostic
3. Predictive
4. Prescriptive
5. General Knowledge

Also determine:
- hypothesis
- confidence (0-100)
- measure
- dimensions
- reasoning

User Question:
"{question}"

Return ONLY valid JSON.

Format:

{{
    "question": "",
    "category": "",
    "hypothesis": "",
    "confidence": 0,
    "measure": "",
    "dimensions": [],
    "reasoning": ""
}}

Do not return markdown.
Do not return explanations.
Only JSON.
"""
    print(f"Qwen Model : {settings.qwen_model}")

    response = client.chat.completions.create(
        model=settings.qwen_model,
        messages=[
            {
                "role": "system",
                "content": "You are an analytics classification engine. Always return JSON only."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.1,
        max_tokens=500,
    )

    result = response.choices[0].message.content

    try:
        return json.loads(result)
    except Exception:
        return {
            "error": "Invalid JSON returned",
            "raw_response": result
        }


if __name__ == "__main__":
    while True:
        user_query = input("\nEnter your query (or type 'exit'): ")

        if user_query.lower() == "exit":
            break

        result = classify_question(user_query)
        print("\n Generated Classification:\n")
        print(result)