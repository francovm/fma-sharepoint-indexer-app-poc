from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from app.settings import Settings


@dataclass(frozen=True)
class RetrievedDocument:
    id: str
    title: str | None
    url: str | None
    path: str | None
    content: str
    score: float | None


class SearchClientError(RuntimeError):
    pass


class SharePointSearchRetriever:
    def __init__(self, settings: Settings):
        self.settings = settings

    def search(self, query: str, top_k: int) -> list[RetrievedDocument]:
        endpoint = self.settings.azure_search_endpoint.rstrip("/")
        index_name = self.settings.azure_search_index_name
        url = f"{endpoint}/indexes/{index_name}/docs/search"

        payload: dict[str, Any] = {
            "search": query,
            "top": top_k,
            "select": ",".join(
                [
                    "id",
                    "metadata_spo_item_name",
                    "metadata_spo_item_path",
                    "metadata_spo_item_weburi",
                    "metadata_spo_item_last_modified",
                    "content",
                ]
            ),
        }

        if self.settings.azure_search_query_type:
            payload["queryType"] = self.settings.azure_search_query_type

        if self.settings.azure_search_semantic_config:
            payload["queryType"] = "semantic"
            payload["semanticConfiguration"] = self.settings.azure_search_semantic_config

        response = requests.post(
            url,
            params={"api-version": self.settings.azure_search_api_version},
            headers={
                "Content-Type": "application/json",
                "api-key": self.settings.azure_search_query_key,
            },
            json=payload,
            timeout=30,
        )

        if not response.ok:
            raise SearchClientError(f"Azure AI Search query failed: {response.status_code} {response.text}")

        documents: list[RetrievedDocument] = []
        for item in response.json().get("value", []):
            content = (item.get("content") or "").strip()
            if not content:
                continue

            documents.append(
                RetrievedDocument(
                    id=str(item.get("id") or ""),
                    title=item.get("metadata_spo_item_name"),
                    url=item.get("metadata_spo_item_weburi"),
                    path=item.get("metadata_spo_item_path"),
                    content=content[: self.settings.rag_max_source_chars],
                    score=item.get("@search.score") or item.get("@search.rerankerScore"),
                )
            )

        return documents
