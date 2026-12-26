# Distributed Cache Simulator

A sharded cache has to manage time-based expiry as well as placement across nodes. The project makes cache hit/miss replay and scale-out key movement separate experiments.

[![Tests](https://github.com/Ykpern/distributed-cache-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/distributed-cache-simulator/actions/workflows/tests.yml)

## Ownership and lifetime are orthogonal

The core cache hashes keys to shard indices and applies expiration times. The consistent-hashing model constructs a sorted ring of virtual nodes, maps hash positions to owners, then compares owners before and after adding one node and samples distribution using synthetic keys.

Hash-ring placement chooses where a key belongs; TTL decides whether a stored value is still usable. Virtual-node distribution is sampled independently from the recorded workload and does not measure cache server latency.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`cache_ring.py`](cache_ring.py) | Simulate sharded TTL cache | `Cache` |
| [`cache_replay.py`](cache_replay.py) | Hit rate and remapping report (scenario orchestration) | `base_run`, `run` |
| [`consistent_hashing.py`](consistent_hashing.py) | Compare consistent-hash rings | `hash_key`, `Ring`, `analyze` |

## Expiration and resharding answer different questions

A cached key is read before expiry and at the expiry boundary, followed by a missing-key lookup. The fixture hit rate is one third; the ring comparison separately measures keys moved when adding a node.

`nodes` sets the shard count; `operations` contains key, time and set/get parameters, including TTL for sets.

Input from [`examples/scenario.json`](examples/scenario.json):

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

| Measurement | Result | Report field |
| --- | --- | --- |
| Core cache hit ratio | `0.3333333333333333` | `hit_rate` |
| Sample keys changing owner after scale-out | `1` | `engineering_analysis.moved` |
| Owner counts for synthetic keys | `{"0": 283, "1": 278, "2": 186, "3": 253}` | `engineering_analysis.synthetic_distribution` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/distributed-cache-simulator.git
cd distributed-cache-simulator
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Increase the configured node count and add sample keys; compare placement and cache expiration independently.

## Model assumptions and limits

No real network replication, failover, consistency protocol or performance benchmark is provided.

## Algorithm verification

[`test_consistent_hashing.py`](test_consistent_hashing.py) checks the sample invariants, including:

```python
self.assertEqual(sum(report['synthetic_distribution'].values()), 1000)
self.assertEqual(len(report['assignments']), 2)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_cache_ring.py
python test_cache_replay.py
python test_server.py
python test_consistent_hashing.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
