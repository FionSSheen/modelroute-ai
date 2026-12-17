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