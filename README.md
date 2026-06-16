# SharePoint RAG starter

This workspace is a starter custom RAG app for a SharePoint site indexed into Azure AI Search using the SharePoint in Microsoft 365 indexer.

The basic flow is:

```mermaid
flowchart LR
  SP["SharePoint site"] --> IDX["Azure AI Search SharePoint indexer"]
  IDX --> SI["Azure AI Search index"]
  UI["Custom app / API"] --> RET["Retrieve relevant SharePoint docs"]
  RET --> SI
  RET --> LLM["Azure OpenAI chat model"]
  LLM --> UI
```

## Important security choice

The SharePoint indexer can ingest content into a search index. Your app must still enforce the same permissions users have in SharePoint. For a production app, decide one of these before going live:

1. Use SharePoint indexer ACL ingestion and apply user permission filters at query time.
2. Keep the index restricted to content all app users are allowed to see.
3. Use a different production pattern that queries SharePoint under the signed-in user's identity.

Without this, a custom app can accidentally reveal documents to users who should not see them.

## What is included

- `app/main.py`: FastAPI app with `/health` and `/chat`.
- `app/retrieval.py`: Azure AI Search REST retrieval over the SharePoint index.
- `app/llm.py`: Azure OpenAI answer generation with citations.
- `scripts/provision_search.py`: Creates or updates the Azure AI Search data source, index, and indexer using the SharePoint preview API.
- `.env.example`: Required configuration values.

## Prerequisites

- Azure AI Search, Basic tier or higher.
- SharePoint in Microsoft 365 document library.
- Microsoft Entra app registration for the indexer.
- Azure OpenAI chat model deployment.
- Python 3.11+.

Microsoft's SharePoint in Microsoft 365 indexer is currently preview and uses the `2026-05-01-preview` REST API. Review the current Microsoft docs before production rollout:

- [Index content from SharePoint in Microsoft 365](https://learn.microsoft.com/en-us/azure/search/search-how-to-index-sharepoint-online)
- [Create a vector index in Azure AI Search](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-create-index)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your Azure AI Search, Azure OpenAI, SharePoint, and Entra values.

## Provision the SharePoint indexer

```bash
python scripts/provision_search.py
```

The script creates:

- Data source: `sharepoint-datasource`
- Index: `sharepoint-index`
- Indexer: `sharepoint-indexer`

For the first production pass, use application permissions with a client secret only if your security team accepts it. Prefer managed identity/federated credentials where possible.

## Run the app

```bash
uvicorn app.main:app --reload --port 8000
```

Test it:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"What policies mention onboarding?", "top_k":5}'
```

## Next hardening steps

- Add authentication to the custom app.
- Preserve and enforce SharePoint ACLs at query time.
- Add observability for search queries, source documents, latency, token usage, and failed indexer runs.
- Add an evaluation set of real user questions and expected source documents.
- Consider semantic ranking or integrated vectorization after the keyword retrieval baseline is working.
