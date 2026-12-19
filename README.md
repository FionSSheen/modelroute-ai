# modelroute-ai
Intelligent multi-LLM gateway for task-aware model routing, cost optimization, caching, reliability and performance benchmarking.
## Day 12 — Hosted AI Model Integration

ModelRoute AI supports an optional hosted AI provider integration alongside its existing mock providers.

### Hosted Models

| Model | Provider | Intended Purpose |
|---|---|---|
| GPT-OSS 20B | GroqCloud | Simple tasks and faster responses |
| GPT-OSS 120B | GroqCloud | Complex tasks and advanced reasoning |

### Implemented Features

- GroqCloud API provider adapter
- Secure environment-based API key configuration
- Optional live model activation
- Automatic model routing based on task complexity
- Manual model selection
- Provider error handling
- Retry and fallback mechanisms
- Mock-mode compatibility
- Token and estimated cost tracking
- Cache integration
- Live configuration status endpoint
- Automated provider and integration tests

### Security and Cost Control

- API credentials are excluded from version control.
- The `.env.example` file provides a configuration template without secrets.
- Hosted model generation is disabled by default.
- Mock mode operates without external API requests.
- Hosted API usage must remain within applicable free-tier limits.

### Testing Status

The project has passed 91 automated tests, including simulated hosted-provider integration tests.

Actual hosted model generation and live performance benchmarking remain pending.

### Development Status

Day 12 implementation completed in mock and simulated-provider testing modes. Live API validation is pending.

## Day 13 - Offline Benchmarking and Evaluation

### Implemented Features

- Reproducible offline benchmarking engine
- Five routing policy comparisons
- Held-out prompt evaluation
- Latency and token usage measurement
- Task and complexity classification diagnostics
- Exact and semantic cache evaluation
- Automated CSV and Markdown report generation
- Isolated temporary benchmark database

### Benchmark Results

- Held-out prompts: 54
- Routing policies evaluated: 5
- Routing benchmark requests: 270
- Task classification agreement: 59.26%
- Complexity classification agreement: 37.04%
- Automatic routing target agreement: 50%
- Automatic routing average latency: 138.23 ms
- Profile-based average latency: 112.21 ms
- Routing benchmark failures: 0
- Exact cache repeat hit rate: 100%
- Observed changed-meaning cache hits: 0

### Testing

106 automated tests passed with one dependency warning.

### Limitations

All benchmark results were obtained using mock models.
Real model response quality, hosted API latency and
actual cost savings have not yet been validated.

### Future Improvements

- Improve mathematics and reasoning classification
- Improve prompt complexity estimation
- Optimize automatic model selection
- Improve semantic cache accuracy
- Evaluate improvements using fresh held-out prompts

## Day 14 - Intelligent Routing Optimization

The routing engine was enhanced using regular-expression
task classification, weighted complexity scoring and
requirement-aware model selection.

### Improvements

- Expanded task classification patterns.
- Improved mathematics and reasoning detection.
- Weighted prompt complexity analysis.
- Requirement-aware fast and advanced model selection.
- Preserved mock and hosted provider compatibility.
- Added 30 intelligent routing regression tests.
- Created a balanced 54-prompt evaluation dataset.
- Implemented reproducible baseline comparison.

### Comparative Benchmark Results

Both router versions were evaluated using the same
54 fresh prompts in offline mock mode.

| Metric | Day 13 | Day 14 |
|---|---:|---:|
| Task agreement | 64.81% | 75.93% |
| Complexity agreement | 33.33% | 57.41% |
| Model selection agreement | 53.70% | 77.78% |
| Advanced model usage | 20.37% | 18.52% |
| Mean routing latency | 0.0122 ms | 0.2698 ms |
| Automated tests passed | 106 | 136 |

### Development Dataset Results

- Task classification agreement: 100%
- Complexity agreement: 73.61%
- Model selection agreement: 88.89%

### Reproduce the Benchmark

Run from the project root:

```bash
python -m benchmarks.day14.compare
```

The original router is preserved using the Git tag
`day13-baseline`.

### Run Automated Tests

```bash
python -m pytest -q
```

Current result: 136 passed.

### Limitations

- Evaluation labels represent manually assigned preferences.
- Development-set results are higher than fresh-set results.
- Mathematics and reasoning classification need improvement.
- Advanced model selection remains too conservative.
- The proposed accuracy targets were not fully achieved.
- The evaluation dataset and routing rules share an author.
- Routing latency excludes model generation and network time.
- Real model quality and cost savings are not yet validated.
- Live API validation remains pending.
