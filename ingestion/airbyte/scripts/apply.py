#!/usr/bin/env python3
"""Aplica de forma declarativa e idempotente os recursos em ingestion/airbyte/resources no Airbyte.

    resources/sources/<name>.yaml        -> {name, configuration}
    resources/destinations/<name>.yaml   -> {name, configuration}
    resources/connections/<name>.yaml    -> {name, source, destination, ...demais campos da Public API}

O repo é a fonte da verdade: recursos existentes (mesmo `name`) são sobrescritos via PATCH.
${VAR} nos valores é preenchido a partir do ambiente (.env, exportado pelo Makefile).

Uso: make airbyte-setup
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

RESOURCES = Path(__file__).resolve().parents[1] / "resources"

DEFAULTS = {
    "AIRBYTE_URL": "http://localhost:18080",
    # Airbyte (abctl/kind) enxerga o compose pelo host
    "CRM_PG_HOST": "host.docker.internal",
    "AIRBYTE_S3_ENDPOINT": "http://host.docker.internal:9000",
    "AIRBYTE_ICEBERG_REST_URI": "http://host.docker.internal:8181/catalog",
}


def env(name: str) -> str:
    value = os.getenv(name) or DEFAULTS.get(name)
    if not value:
        sys.exit(f"variável obrigatória ausente: {name}")
    return value


def substitute(value):
    """Troca ${VAR} depois do parse (valores com aspas/":" não quebram o YAML)."""
    if isinstance(value, dict):
        return {k: substitute(v) for k, v in value.items()}
    if isinstance(value, list):
        return [substitute(v) for v in value]
    if isinstance(value, str):
        return re.sub(r"\$\{(\w+)\}", lambda m: env(m.group(1)), value)
    return value


def load(kind: str) -> list[dict]:
    docs = []
    for path in sorted((RESOURCES / kind).glob("*.yaml")):
        doc = substitute(yaml.safe_load(path.read_text()))
        if doc.get("name") != path.stem:
            sys.exit(f"{path}: o campo name ({doc.get('name')}) deve ser igual ao nome do arquivo")
        docs.append(doc)
    return docs


class Airbyte:
    def __init__(self) -> None:
        self.base = env("AIRBYTE_URL").rstrip("/") + "/api/public/v1"
        token = self.req("POST", "/applications/token", {
            "client_id": env("AIRBYTE_CLIENT_ID"), "client_secret": env("AIRBYTE_CLIENT_SECRET"),
            "grant-type": "client_credentials",
        }, auth=False)
        self.token = token["access_token"]
        self.workspace_id = self.req("GET", "/workspaces")["data"][0]["workspaceId"]

    def req(self, method: str, path: str, body: dict | None = None, auth: bool = True) -> dict:
        req = urllib.request.Request(self.base + path, method=method, data=json.dumps(body).encode() if body else None)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")
        if auth:
            req.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read() or "{}")
        except urllib.error.HTTPError as exc:
            sys.exit(f"{method} {path} -> {exc.code}: {exc.read().decode()[:2000]}")

    def apply(self, kind: str, payload: dict, id_field: str) -> str:
        name = payload["name"]
        existing = self.req("GET", f"/{kind}?workspaceIds={self.workspace_id}&limit=100").get("data", [])
        for item in existing:
            if item["name"] == name:
                self.req("PATCH", f"/{kind}/{item[id_field]}", {k: v for k, v in payload.items() if k != "name"})
                print(f"{kind}: '{name}' atualizado")
                return item[id_field]
        created = self.req("POST", f"/{kind}", {"workspaceId": self.workspace_id, **payload})
        print(f"{kind}: '{name}' criado")
        return created[id_field]


def main() -> None:
    ab = Airbyte()
    sources = {d["name"]: ab.apply("sources", d, "sourceId") for d in load("sources")}
    destinations = {d["name"]: ab.apply("destinations", d, "destinationId") for d in load("destinations")}

    print()
    for doc in load("connections"):
        source, destination = doc.pop("source"), doc.pop("destination")
        if source not in sources or destination not in destinations:
            sys.exit(f"connection {doc['name']}: source/destination inexistente ({source} -> {destination})")
        conn_id = ab.apply("connections", {**doc, "sourceId": sources[source],
                                           "destinationId": destinations[destination]}, "connectionId")
        print(f"  {doc['name']}: connectionId={conn_id}")
    print("\nPara a DAG landing_crm_cdc: AIRBYTE_CRM_CONNECTION_ID=<connectionId de crm_cdc_to_landing> no .env")


if __name__ == "__main__":
    main()
