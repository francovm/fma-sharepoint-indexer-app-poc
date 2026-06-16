from __future__ import annotations

import os
from typing import Any

import requests
from dotenv import load_dotenv


load_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


SEARCH_ENDPOINT = require_env("AZURE_SEARCH_ENDPOINT").rstrip("/")
SEARCH_ADMIN_KEY = require_env("AZURE_SEARCH_ADMIN_KEY")
SEARCH_API_VERSION = os.getenv("AZURE_SEARCH_API_VERSION", "2026-05-01-preview")

INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX_NAME", "sharepoint-index")
DATA_SOURCE_NAME = os.getenv("AZURE_SEARCH_DATA_SOURCE_NAME", "sharepoint-datasource")
INDEXER_NAME = os.getenv("AZURE_SEARCH_INDEXER_NAME", "sharepoint-indexer")


def search_request(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = requests.request(
        method,
        f"{SEARCH_ENDPOINT}{path}",
        params={"api-version": SEARCH_API_VERSION},
        headers={"Content-Type": "application/json", "api-key": SEARCH_ADMIN_KEY},
        json=payload,
        timeout=60,
    )
    if not response.ok:
        raise RuntimeError(f"{method} {path} failed: {response.status_code} {response.text}")
    if response.text:
        return response.json()
    return {}


def build_connection_string() -> str:
    parts = [
        f"SharePointOnlineEndpoint={require_env('SHAREPOINT_SITE_URL')}",
        f"ApplicationId={require_env('ENTRA_APP_ID')}",
        f"TenantId={require_env('ENTRA_TENANT_ID')}",
    ]

    app_secret = os.getenv("ENTRA_APP_SECRET")
    federated_app_id = os.getenv("FEDERATED_CREDENTIAL_APP_ID")

    if app_secret and federated_app_id:
        raise RuntimeError("ENTRA_APP_SECRET and FEDERATED_CREDENTIAL_APP_ID are mutually exclusive.")
    if app_secret:
        parts.append(f"ApplicationSecret={app_secret}")
    elif federated_app_id:
        parts.append(f"FederatedCredentialApplicationId={federated_app_id}")
    else:
        raise RuntimeError("Set either ENTRA_APP_SECRET or FEDERATED_CREDENTIAL_APP_ID.")

    return ";".join(parts)


def create_or_update_data_source() -> None:
    container: dict[str, Any] = {"name": os.getenv("SHAREPOINT_CONTAINER_NAME", "defaultSiteLibrary")}
    container_query = os.getenv("SHAREPOINT_CONTAINER_QUERY")
    if container_query:
        container["query"] = container_query

    payload = {
        "name": DATA_SOURCE_NAME,
        "type": "sharepoint",
        "credentials": {"connectionString": build_connection_string()},
        "container": container,
    }
    search_request("PUT", f"/datasources/{DATA_SOURCE_NAME}", payload)


def create_or_update_index() -> None:
    payload = {
        "name": INDEX_NAME,
        "fields": [
            {"name": "id", "type": "Edm.String", "key": True, "searchable": False, "filterable": True},
            {
                "name": "metadata_spo_item_name",
                "type": "Edm.String",
                "searchable": True,
                "filterable": False,
                "sortable": False,
                "facetable": False,
                "retrievable": True,
            },
            {
                "name": "metadata_spo_item_path",
                "type": "Edm.String",
                "searchable": False,
                "filterable": False,
                "sortable": False,
                "facetable": False,
                "retrievable": True,
            },
            {
                "name": "metadata_spo_item_weburi",
                "type": "Edm.String",
                "searchable": False,
                "filterable": False,
                "sortable": False,
                "facetable": False,
                "retrievable": True,
            },
            {
                "name": "metadata_spo_item_content_type",
                "type": "Edm.String",
                "searchable": False,
                "filterable": True,
                "sortable": False,
                "facetable": True,
                "retrievable": True,
            },
            {
                "name": "metadata_spo_item_last_modified",
                "type": "Edm.DateTimeOffset",
                "searchable": False,
                "filterable": False,
                "sortable": True,
                "facetable": False,
                "retrievable": True,
            },
            {
                "name": "metadata_spo_item_size",
                "type": "Edm.Int64",
                "searchable": False,
                "filterable": False,
                "sortable": False,
                "facetable": False,
                "retrievable": True,
            },
            {
                "name": "content",
                "type": "Edm.String",
                "searchable": True,
                "filterable": False,
                "sortable": False,
                "facetable": False,
                "retrievable": True,
                "analyzer": "en.microsoft",
            },
        ],
        "semantic": {
            "configurations": [
                {
                    "name": "sharepoint-semantic-config",
                    "prioritizedFields": {
                        "titleField": {"fieldName": "metadata_spo_item_name"},
                        "prioritizedContentFields": [{"fieldName": "content"}],
                        "prioritizedKeywordsFields": [{"fieldName": "metadata_spo_item_content_type"}],
                    },
                }
            ]
        },
    }
    search_request("PUT", f"/indexes/{INDEX_NAME}", payload)


def key_source_field() -> str:
    container_name = os.getenv("SHAREPOINT_CONTAINER_NAME", "defaultSiteLibrary")
    if container_name in {"allSiteLists", "allSitePages", "allSiteContent"}:
        return "metadata_spo_site_asset_item_id"
    return "metadata_spo_site_library_item_id"


def create_or_update_indexer() -> None:
    payload = {
        "name": INDEXER_NAME,
        "dataSourceName": DATA_SOURCE_NAME,
        "targetIndexName": INDEX_NAME,
        "parameters": {
            "configuration": {
                "indexedFileNameExtensions": os.getenv("INDEXED_FILE_EXTENSIONS", ".pdf,.docx,.pptx,.xlsx,.txt,.md"),
                "excludedFileNameExtensions": os.getenv("EXCLUDED_FILE_EXTENSIONS", ".png,.jpg,.jpeg,.gif,.zip"),
                "dataToExtract": "contentAndMetadata",
            }
        },
        "fieldMappings": [
            {
                "sourceFieldName": key_source_field(),
                "targetFieldName": "id",
                "mappingFunction": {"name": "base64Encode"},
            }
        ],
    }
    search_request("PUT", f"/indexers/{INDEXER_NAME}", payload)


def main() -> None:
    create_or_update_data_source()
    create_or_update_index()
    create_or_update_indexer()
    print(f"Provisioned data source '{DATA_SOURCE_NAME}', index '{INDEX_NAME}', and indexer '{INDEXER_NAME}'.")


if __name__ == "__main__":
    main()
