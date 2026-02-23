# Performance Baseline

Latest local baseline (mock-provider mode):

```json
{
  "run_at": "2026-02-22 22:15:12",
  "health": {
    "count": 40,
    "p50_ms": 2.76,
    "p95_ms": 3.43,
    "avg_ms": 2.87
  },
  "rag": {
    "count": 20,
    "p50_ms": 2333.3,
    "p95_ms": 2342.59,
    "avg_ms": 2331.9
  }
}
```

Notes:
- This baseline is local and mock-provider based.
- Capture another baseline in Docker and staging for release sign-off.
