from __future__ import annotations

from openai import AzureOpenAI

from app.retrieval import RetrievedDocument
from app.settings import Settings


SYSTEM_PROMPT = """You answer questions using only the supplied SharePoint sources.
If the sources do not contain enough information, say you do not know.
Use short, direct answers. Cite sources inline with [1], [2], etc."""


class AnswerGenerator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = AzureOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
        )

    def answer(self, question: str, documents: list[RetrievedDocument]) -> str:
        if not documents:
            return "I could not find relevant SharePoint content for that question."

        context = "\n\n".join(
            f"[{index}] Title: {doc.title or 'Untitled'}\n"
            f"URL: {doc.url or doc.path or 'No URL'}\n"
            f"Content:\n{doc.content}"
            for index, doc in enumerate(documents, start=1)
        )

        response = self.client.chat.completions.create(
            model=self.settings.azure_openai_chat_deployment,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nSharePoint sources:\n{context}",
                },
            ],
            temperature=0.2,
        )

        return response.choices[0].message.content or ""
