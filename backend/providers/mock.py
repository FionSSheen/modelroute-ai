
import time

from backend.providers.base import (
    BaseProvider,
    ProviderResponse
)


class MockProvider(BaseProvider):

    def __init__(self, model_id, delay):
        self.model_id = model_id
        self.delay = delay

    def generate(self, prompt):
        start = time.perf_counter()

        time.sleep(self.delay)

        if self.model_id == "mock-fast":
            response = f"Mock fast response to: {prompt}"
        else:
            response = f"Mock advanced response to: {prompt}"

        latency = (time.perf_counter() - start) * 1000

        return ProviderResponse(
            model=self.model_id,
            response=response,
            input_tokens=len(prompt.split()),
            output_tokens=len(response.split()),
            latency_ms=round(latency, 2),
            estimated_cost=0.0
        )
  