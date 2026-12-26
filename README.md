# Distributed Cache Simulator

[![Tests](https://github.com/Ykpern/distributed-cache-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/distributed-cache-simulator/actions/workflows/tests.yml)

A sharded cache has to manage time-based expiry as well as placement across nodes. The project makes cache hit/miss replay and scale-out key movement separate experiments.

## How it works

The core cache hashes keys to shard indices and applies expiration times. The consistent-hashing model constructs a sorted ring of virtual nodes, maps hash positions to owners, then compares owners before and after adding one node and samples distribution using synthetic keys.

### Consistent-hash ring comparison

The ring comparison maps the same sample key set onto two virtual-node rings and counts owner changes after adding a node.

```mermaid
flowchart LR
    A["Current node count"] --> B["Hash each virtual node and sort ring"]
    A --> C["Build second ring with one extra node"]
    D["Distinct cache keys"] --> E["Hash key to ring coordinate"]
    E --> F["Binary-search current ring"]
    B --> F
    E --> G["Binary-search scaled ring"]
    C --> G
    F --> H{"Owner differs between rings?"}
    G --> H
    H -->|Yes| I["Count remapped key"]
    H -->|No| J["Count unchanged key"]
    C --> K["Sample ownership of 1000 synthetic keys"]
    I --> L["Scale-out placement report"]
    J --> L
    K --> L
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/distributed-cache-simulator.git
cd distributed-cache-simulator
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`nodes` sets the shard count; `operations` contains key, time and set/get parameters, including TTL for sets.

| Field | Shape in the fixture |
| --- | --- |
| `nodes` | integer |
| `operations` | array (4 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "nodes": 3,
  "operations": [
    {
      "op": "set",
      "key": "a",
      "value": "x",
      "ttl": 3,
      "time": 0
    },
    {
      "op": "get",
      "key": "a",
      "time": 1
    },
    {
      "op": "get",
      "key": "a",
      "time": 3
    },
    {
      "op": "get",
      "key": "missing",
      "time": 4
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `hit_rate` | Core cache hit ratio | `0.3333333333333333` |
| `engineering_analysis.moved` | Sample keys changing owner after scale-out | `1` |
| `engineering_analysis.synthetic_distribution` | Owner counts for synthetic keys | `{"0": 283, "1": 278, "2": 186, "3": 253}` |

The `engineering_analysis` section comes from `consistent_hashing.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Increase the configured node count and add sample keys; compare placement and cache expiration independently.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`cache_ring.py`](cache_ring.py) | Simulate sharded TTL cache. |
| [`cache_replay.py`](cache_replay.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`consistent_hashing.py`](consistent_hashing.py) | Compare consistent-hash rings. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `consistent_hashing.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_consistent_hashing.py`](test_consistent_hashing.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(sum(report['synthetic_distribution'].values()), 1000)
self.assertEqual(len(report['assignments']), 2)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_cache_ring.py
python test_cache_replay.py
python test_server.py
python test_consistent_hashing.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

No real network replication, failover, consistency protocol or performance benchmark is provided.
