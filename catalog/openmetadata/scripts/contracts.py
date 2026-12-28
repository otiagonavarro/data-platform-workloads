#!/usr/bin/env python3
"""Data contracts (ODCS v3.1.0) e data products (ODPS v1.1.0, Bitol) do lakehouse no OpenMetadata.

    generate  gera data-contracts/odcs/** a partir dos artefatos do dbt (manifest.json + catalog.json)
    validate  valida ODCS/ODPS contra os JSON Schemas oficiais (schemas/) e as referências cruzadas
    apply     publica no OpenMetadata: domínios, contratos (ligados às tabelas) e data products (ports)

Uso: make catalog-contracts-generate | catalog-contracts-validate | catalog-contracts-apply
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]  # catalog/openmetadata
REPO = HERE.parents[1]
CONTRACTS = HERE / "data-contracts" / "odcs"
PRODUCTS = HERE / "data-products" / "odps"
DOMAINS = HERE / "domains" / "domains.yaml"
SCHEMAS = HERE / "schemas"
DBT_TARGET = Path(os.getenv("DBT_TARGET_PATH", REPO / "transformation" / "dbt" / "target"))

ODCS_VERSION = "v3.1.0"
LAYERS = ("source_aligned", "consumer_aligned")
TRINO_CATALOG = "lakehouse"
OM_DATABASE = "lakehouse_trino.lakehouse"  # serviço Trino no OM + catálogo

# --------------------------------------------------------------------------------------------- generate
LOGICAL = {
    "varchar": "string", "char": "string", "integer": "integer", "bigint": "integer", "smallint": "integer",
    "decimal": "number", "double": "number", "real": "number", "boolean": "boolean", "date": "date",
    "timestamp": "timestamp", "array": "array", "row": "object", "map": "object",
}

SLA = {
    "source_aligned": [
        {"property": "latency", "value": 1, "unit": "h", "description": "landing -> source_aligned"},
        {"property": "frequency", "value": 30, "unit": "m", "description": "disparado por novos dados na landing"},
        {"property": "retention", "value": 365, "unit": "d"},
    ],
    "consumer_aligned": [
        {"property": "latency", "value": 2, "unit": "h", "description": "landing -> consumer_aligned"},
        {"property": "frequency", "value": 30, "unit": "m", "description": "após cada build do source_aligned"},
        {"property": "retention", "value": 365, "unit": "d"},
    ],
}


def logical_type(physical: str) -> str:
    base = physical.lower().split("(")[0].strip()
    if base.startswith("timestamp"):
        return "timestamp"
    return LOGICAL.get(base, "string")


def contract_id(layer: str, model: str) -> str:
    return f"crm-lakehouse-{layer}-{model}".replace("_", "-")


def contract_path(layer: str, model: str, domain: str) -> Path:
    group = model.split("__")[0] if layer == "source_aligned" else domain
    return CONTRACTS / layer / group / f"{model}.odcs.yaml"


def quality_from_tests(manifest: dict, node_id: str, schema: str) -> tuple[dict[str, list], list]:
    by_column: dict[str, list] = {}
    table_level: list = []
    for node in manifest["nodes"].values():
        if node["resource_type"] != "test" or node_id not in node.get("depends_on", {}).get("nodes", []):
            continue
        meta = node.get("test_metadata") or {}
        name, kwargs = meta.get("name"), meta.get("kwargs", {})
        column = node.get("column_name") or kwargs.get("column_name")
        severity = "warning" if node.get("config", {}).get("severity", "error").lower() == "warn" else "error"
        rule = None
        if name == "not_null":
            rule = {"type": "library", "metric": "nullValues", "mustBe": 0, "dimension": "completeness"}
        elif name == "unique":
            rule = {"type": "library", "metric": "duplicateValues", "mustBe": 0, "dimension": "uniqueness"}
        elif name == "accepted_values":
            values = kwargs.get("values") or (kwargs.get("arguments") or {}).get("values")
            rule = {"type": "library", "metric": "invalidValues", "arguments": {"validValues": values},
                    "mustBe": 0, "dimension": "conformity"}
        elif name == "relationships":
            to = kwargs.get("to", "")
            parent = to.split("'")[1] if "'" in to else to
            field = kwargs.get("field")
            rule = {
                "type": "sql", "dimension": "consistency", "mustBe": 0,
                "description": f"{column} deve existir em {parent}.{field}",
                "query": (f"SELECT count(*) FROM {TRINO_CATALOG}.{schema}.{{object}} c "
                          f"LEFT JOIN {TRINO_CATALOG}.source_aligned.{parent} p ON c.{column} = p.{field} "
                          f"WHERE c.{column} IS NOT NULL AND p.{field} IS NULL"),
            }
        if rule is None:
            continue
        rule = {"name": node["name"][:120], **rule, "severity": severity,
                "customProperties": [{"property": "dbtTest", "value": node["unique_id"]}]}
        (by_column.setdefault(column, []) if column else table_level).append(rule)
    return by_column, table_level


def build_contract(manifest: dict, catalog: dict, node: dict) -> tuple[Path, dict]:
    layer, model = node["schema"], node["name"]
    meta = {**node.get("config", {}).get("meta", {}), **node.get("meta", {})}
    domain = meta.get("domain", "crm")
    if layer == "source_aligned":
        product = "crm_operational_state" if model.startswith("crm_db__") else "crm_domain_events"
        domain_name = "crm"
    else:
        product, domain_name = meta.get("data_product", model), domain
    cat_cols = catalog["nodes"].get(node["unique_id"], {}).get("columns", {})
    yml_cols = node.get("columns", {})
    by_column, table_quality = quality_from_tests(manifest, node["unique_id"], layer)

    properties = []
    for col in sorted(cat_cols.values(), key=lambda c: c["index"]):
        name, physical = col["name"], col["type"]
        doc = yml_cols.get(name, {})
        rules = by_column.get(name, [])
        metrics = {r.get("metric") for r in rules}
        prop = {"name": name, "logicalType": logical_type(physical), "physicalType": physical}
        if doc.get("description"):
            prop["description"] = doc["description"]
        if "nullValues" in metrics:
            prop["required"] = True
        if "duplicateValues" in metrics:
            prop["unique"] = True
            if "nullValues" in metrics:
                prop.update(primaryKey=True, primaryKeyPosition=1)
        if (doc.get("meta") or {}).get("pii") or (doc.get("config", {}).get("meta") or {}).get("pii"):
            prop["classification"] = "restricted"
            prop["tags"] = ["pii"]
        if rules:
            prop["quality"] = [{**r, "query": r["query"].replace("{object}", model)} if "query" in r else r
                               for r in rules]
        properties.append(prop)

    contract = {
        "apiVersion": ODCS_VERSION,
        "kind": "DataContract",
        "id": contract_id(layer, model),
        "name": model,
        "version": "1.0.0",
        "status": "active",
        "domain": domain_name,
        "dataProduct": product,
        "tenant": "data-platform",
        "tags": ["crm", layer, domain_name],
        "description": {
            "purpose": node.get("description") or f"Tabela {model} da camada {layer}.",
            "usage": f"Consumo via Trino: SELECT ... FROM {TRINO_CATALOG}.{layer}.{model}",
            "limitations": "Dados sintéticos gerados pelo crm-synth; não usar para decisões reais.",
        },
        "servers": [{
            "server": "lakehouse-trino-local", "type": "trino", "environment": "local",
            "host": "trino", "port": 8080, "catalog": TRINO_CATALOG, "schema": layer,
            "description": "Iceberg (RustFS + Lakekeeper) via Trino",
        }],
        "schema": [{
            "name": model,
            "physicalName": model,
            "physicalType": "table",
            "logicalType": "object",
            "businessName": model.split("__", 1)[-1].replace("_", " "),
            "description": node.get("description") or "",
            "properties": properties,
            "quality": [{"name": f"{model}__not_empty", "type": "library", "metric": "rowCount",
                         "mustBeGreaterThan": 0, "dimension": "completeness", "severity": "error"},
                        *table_quality],
        }],
        "team": {"name": meta.get("owner", "data-platform"),
                 "members": [{"username": meta.get("owner", "data-platform"), "role": "owner"}]},
        "slaProperties": SLA[layer],
        "customProperties": [
            {"property": "layer", "value": layer},
            {"property": "dbtModel", "value": node["unique_id"]},
            {"property": "sourceSystem", "value": meta.get("source_system", "lakehouse")},
        ],
        "authoritativeDefinitions": [
            {"type": "implementation", "url": f"transformation/dbt/{node['original_file_path']}"},
        ],
    }
    return contract_path(layer, model, domain), contract


def cmd_generate(_args) -> None:
    manifest = json.loads((DBT_TARGET / "manifest.json").read_text())
    catalog = json.loads((DBT_TARGET / "catalog.json").read_text())
    for old in CONTRACTS.rglob("*.odcs.yaml"):
        old.unlink()
    count = 0
    for node in manifest["nodes"].values():
        if node["resource_type"] != "model" or node["schema"] not in LAYERS:
            continue
        path, contract = build_contract(manifest, catalog, node)
        path.parent.mkdir(parents=True, exist_ok=True)
        header = ("# Data contract ODCS v3.1.0. GERADO por catalog/openmetadata/scripts/contracts.py generate\n"
                  "# a partir do dbt (descrições, tipos, meta e testes). Altere o modelo dbt, não este arquivo.\n")
        path.write_text(header + yaml.safe_dump(contract, sort_keys=False, allow_unicode=True, width=120))
        count += 1
    print(f"{count} contratos ODCS gerados em {CONTRACTS.relative_to(REPO)}")


# --------------------------------------------------------------------------------------------- validate
def load_all(root: Path, pattern: str) -> dict[Path, dict]:
    return {p: yaml.safe_load(p.read_text()) for p in sorted(root.rglob(pattern))}


def cmd_validate(_args) -> int:
    import jsonschema

    odcs_schema = yaml.safe_load((SCHEMAS / "odcs-v3.1.0.schema.yaml").read_text())
    odps_schema = yaml.safe_load((SCHEMAS / "odps-v1.1.0.schema.yaml").read_text())
    errors: list[str] = []
    contracts = load_all(CONTRACTS, "*.odcs.yaml")
    products = load_all(PRODUCTS, "*.odps.yaml")
    domains = {d["name"] for d in yaml.safe_load(DOMAINS.read_text())["domains"]}

    def check(validator_schema: dict, doc: dict, path: Path) -> None:
        validator = jsonschema.validators.validator_for(validator_schema) # type: ignore
        for err in validator(validator_schema).iter_errors(doc):
            errors.append(f"{path.relative_to(REPO)}: {'/'.join(map(str, err.path))}: {err.message[:200]}")

    ids = {}
    for path, doc in contracts.items():
        check(odcs_schema, doc, path)
        if doc["id"] in ids:
            errors.append(f"{path.relative_to(REPO)}: id duplicado {doc['id']}")
        ids[doc["id"]] = doc
    product_names = set()
    for path, doc in products.items():
        check(odps_schema, doc, path)
        product_names.add(doc["name"])
        if doc.get("domain") not in domains:
            errors.append(f"{path.relative_to(REPO)}: domínio '{doc.get('domain')}' ausente em domains.yaml")
        for kind in ("inputPorts", "outputPorts"):
            for port in doc.get(kind, []):
                if port.get("contractId") not in ids:
                    errors.append(f"{path.relative_to(REPO)}: {kind}.{port['name']} -> contrato inexistente "
                                  f"{port.get('contractId')}")
        for port in doc.get("outputPorts", []):
            contract = ids.get(port.get("contractId"))
            if contract and contract.get("dataProduct") != doc["name"]:
                errors.append(f"{path.relative_to(REPO)}: output port {port['name']} usa contrato do produto "
                              f"'{contract.get('dataProduct')}'")
    for path, doc in contracts.items():
        if doc.get("dataProduct") not in product_names:
            errors.append(f"{path.relative_to(REPO)}: dataProduct '{doc.get('dataProduct')}' sem ODPS")
    for e in errors:
        print("ERRO", e)
    print(f"{len(contracts)} contratos ODCS, {len(products)} data products ODPS, {len(errors)} erro(s)")
    return 1 if errors else 0


# --------------------------------------------------------------------------------------------- apply
class OpenMetadata:
    def __init__(self) -> None:
        self.base = os.getenv("OM_SERVER_URL", "http://localhost:8585/api").rstrip("/")
        self.token = os.getenv("OM_INGESTION_BOT_TOKEN") or sys.exit("OM_INGESTION_BOT_TOKEN ausente")

    def req(self, method: str, path: str, body=None, content_type: str = "application/json", ok404: bool = False):
        data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.base + path, method=method, data=data)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Content-Type", content_type)
        req.add_header("Accept", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            if ok404 and exc.code == 404:
                return None
            sys.exit(f"{method} {path} -> {exc.code}: {exc.read().decode()[:1500]}")

    def table_id(self, fqn: str) -> str:
        table = self.req("GET", f"/v1/tables/name/{urllib.parse.quote(fqn, safe='')}", ok404=True)
        if not table:
            sys.exit(f"tabela {fqn} não existe no OpenMetadata (rode a ingestão database/trino_lakehouse antes)")
        return table["id"]


def table_fqn(contract: dict) -> str:
    server = contract["servers"][0]
    return f"{OM_DATABASE}.{server['schema']}.{contract['schema'][0]['physicalName']}"


def product_description(doc: dict) -> str:
    d = doc.get("description", {})
    parts = [d.get("purpose", "")]
    if d.get("usage"):
        parts.append(f"**Uso:** {d['usage']}")
    if d.get("limitations"):
        parts.append(f"**Limitações:** {d['limitations']}")
    parts.append(f"_Definido em ODPS {doc['apiVersion']}: catalog/openmetadata/data-products/odps (id `{doc['id']}`)._")
    return "\n\n".join(p for p in parts if p)


def cmd_apply(args) -> int:
    if cmd_validate(args):
        sys.exit("validação falhou; nada foi aplicado")
    om = OpenMetadata()

    for domain in yaml.safe_load(DOMAINS.read_text())["domains"]:
        om.req("PUT", "/v1/domains", domain)
        print(f"domain: {domain['name']} ({domain['domainType']})")

    contracts = {doc["id"]: (path, doc) for path, doc in load_all(CONTRACTS, "*.odcs.yaml").items()}
    tables: dict[str, str] = {}
    for cid, (path, doc) in contracts.items():
        fqn = table_fqn(doc)
        tables[cid] = om.table_id(fqn)
        query = urllib.parse.urlencode({"entityId": tables[cid], "entityType": "table", "mode": "replace",
                                        "createTestCases": "false"})
        om.req("PUT", f"/v1/dataContracts/odcs/yaml?{query}", path.read_bytes(), content_type="application/yaml")
    print(f"data contracts: {len(contracts)} aplicados (ODCS -> tabelas Trino)")

    for doc in load_all(PRODUCTS, "*.odps.yaml").values():
        name = doc["name"]
        layer = next((c["value"] for c in doc.get("customProperties", []) if c["property"] == "layer"), "")
        om.req("PUT", "/v1/dataProducts", {
            "name": name,
            "displayName": doc.get("customProperties") and next(
                (c["value"] for c in doc["customProperties"] if c["property"] == "displayName"), name),
            "description": product_description(doc),
            "domains": [doc["domain"]],
            "dataProductType": "RAW_DATA" if layer == "source_aligned" else "DERIVED_DATA",
            "visibility": "ORGANISATION",
        })
        quoted = urllib.parse.quote(name, safe="")
        outputs = [{"id": tables[p["contractId"]], "type": "table"} for p in doc.get("outputPorts", [])]
        inputs = [{"id": tables[p["contractId"]], "type": "table"} for p in doc.get("inputPorts", [])]
        if outputs:  # no OM: tabela -> domínio -> asset do data product -> output port
            om.req("PUT", f"/v1/domains/{urllib.parse.quote(doc['domain'], safe='')}/assets/add", {"assets": outputs})
            om.req("PUT", f"/v1/dataProducts/{quoted}/assets/add", {"assets": outputs})
            om.req("PUT", f"/v1/dataProducts/name/{quoted}/outputPorts/add", {"assets": outputs})
        if inputs:
            om.req("PUT", f"/v1/dataProducts/name/{quoted}/inputPorts/add", {"assets": inputs})
        print(f"data product: {name} ({doc['domain']}) in={len(doc.get('inputPorts', []))} "
              f"out={len(doc.get('outputPorts', []))}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("generate").set_defaults(fn=cmd_generate)
    sub.add_parser("validate").set_defaults(fn=cmd_validate)
    sub.add_parser("apply").set_defaults(fn=cmd_apply)
    args = parser.parse_args()
    sys.exit(args.fn(args) or 0)


if __name__ == "__main__":
    main()
