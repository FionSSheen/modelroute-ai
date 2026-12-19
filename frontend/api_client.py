
import os
import requests


BASE_URL = os.getenv(
    "MODELROUTE_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


class APIError(Exception):
    pass


def api_request(method, endpoint, **kwargs):

    url = BASE_URL + endpoint
    key = os.getenv("MODELROUTE_API_KEY", "").strip()
    if key:
        kwargs.update(headers={"X-API-Key": key}, allow_redirects=False)

    try:

        response = requests.request(
            method,
            url,
            timeout=(5, 120),
            **kwargs
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.ConnectionError:

        raise APIError(
            "Cannot connect to the backend. "
            "Make sure FastAPI is running."
        )

    except requests.exceptions.Timeout:

        raise APIError(
            "The backend request timed out."
        )

    except requests.exceptions.HTTPError as error:

        try:
            detail = error.response.json().get(
                "detail", "Request failed"
            )
        except ValueError:
            detail = "Request failed"

        raise APIError(
            f"HTTP {error.response.status_code}: {detail}"
        )

    except requests.exceptions.RequestException:

        raise APIError(
            "Unable to complete the API request."
        )

    except ValueError:

        raise APIError(
            "The backend returned an invalid response."
        )


def check_health():

    return api_request("GET", "/health")


def get_models():

    return api_request("GET", "/models")


def generate_response(prompt, model="auto", use_cache=True, **options):

    return api_request(
        "POST",
        "/generate",
        json={
            "prompt": prompt,
            "model": model,
            "use_cache": use_cache, **options
        }
    )


def get_overview():

    return api_request(
        "GET", "/analytics/overview"
    )


def get_model_comparison():

    return api_request(
        "GET", "/analytics/models"
    )


def get_task_distribution():

    return api_request(
        "GET", "/analytics/tasks"
    )


def get_cost_analysis():

    return api_request(
        "GET", "/analytics/cost"
    )


def get_cache_efficiency():

    return api_request(
        "GET", "/analytics/cache"
    )


def get_logs(limit=20):

    return api_request(
        "GET",
        "/logs",
        params={"limit": limit}
    )
