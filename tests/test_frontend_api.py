
from unittest.mock import patch, Mock

import pytest
import requests

from frontend.api_client import (
    APIError,
    BASE_URL,
    check_health,
    generate_response,
    get_overview,
    get_models,
    get_model_comparison,
    get_task_distribution,
    get_cost_analysis,
    get_cache_efficiency,
    get_logs
)


def mock_response(data):

    response = Mock()

    response.json.return_value = data

    response.raise_for_status.return_value = None

    return response


def test_health():

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        request.return_value = mock_response({
            "status": "healthy"
        })

        result = check_health()

        assert result["status"] == "healthy"

        request.assert_called_once_with(
            "GET",
            BASE_URL + "/health",
            timeout=(5, 120)
        )


def test_generate_response():

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        request.return_value = mock_response({
            "selected_model": "mock-fast",
            "response": "Mock response"
        })

        result = generate_response(
            "What is Python?",
            "auto",
            True
        )

        assert result["selected_model"] == (
            "mock-fast"
        )

        request.assert_called_once_with(
            "POST",
            BASE_URL + "/generate",
            timeout=(5, 120),
            json={
                "prompt": "What is Python?",
                "model": "auto",
                "use_cache": True
            }
        )


@pytest.mark.parametrize("function, endpoint", [
    (get_models, "/models"),
    (get_overview, "/analytics/overview"),
    (get_model_comparison, "/analytics/models"),
    (get_task_distribution, "/analytics/tasks"),
    (get_cost_analysis, "/analytics/cost"),
    (get_cache_efficiency, "/analytics/cache")
])
def test_get_endpoints(function, endpoint):

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        request.return_value = mock_response({
            "success": True
        })

        result = function()

        assert result["success"] is True

        request.assert_called_once_with(
            "GET",
            BASE_URL + endpoint,
            timeout=(5, 120)
        )


def test_request_history():

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        request.return_value = mock_response({
            "logs": []
        })

        result = get_logs(50)

        assert result["logs"] == []

        request.assert_called_once_with(
            "GET",
            BASE_URL + "/logs",
            timeout=(5, 120),
            params={"limit": 50}
        )


def test_connection_error():

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        request.side_effect = (
            requests.exceptions.ConnectionError()
        )

        with pytest.raises(
            APIError,
            match="Cannot connect"
        ):

            check_health()


def test_timeout():

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        request.side_effect = (
            requests.exceptions.Timeout()
        )

        with pytest.raises(
            APIError,
            match="timed out"
        ):

            check_health()


def test_http_error():

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        response = mock_response({
            "detail": "Model not found"
        })

        response.status_code = 404

        response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError(
                response=response
            )
        )

        request.return_value = response

        with pytest.raises(
            APIError,
            match="404"
        ):

            generate_response(
                "Hello",
                "invalid-model"
            )


def test_invalid_json():

    with patch(
        "frontend.api_client.requests.request"
    ) as request:

        response = mock_response({})

        response.json.side_effect = ValueError(
            "Invalid JSON"
        )

        request.return_value = response

        with pytest.raises(
            APIError,
            match="invalid response"
        ):

            check_health()
