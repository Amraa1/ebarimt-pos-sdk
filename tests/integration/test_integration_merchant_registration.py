"""Capture how staging refuses ``saveOprMerchants`` (merchant registration).

The spec documents only the success body, so the SDK's refusal mapping rests on
an assumed shape (see ``tests/data/merchant_registration.py``). These tests send
requests eBarimt should refuse, print what came back and check that the SDK
reports each refusal as an error, not as a success.

Run with ``-s`` to see the captured responses::

    uv run pytest -m integration -s tests/integration/test_integration_merchant_registration.py

They need, in ``.env`` or the environment:

- ``CLIENT_ID``, ``USERNAME``, ``PASSWORD``: staging login of the operator;
- ``EBARIMT_API_KEY``: the staging ``X-API-KEY``;
- ``EBARIMT_POS_NO``: the operator's staging POS number;
- ``EBARIMT_REGISTERED_TIN``: a TIN already registered under that POS.

Without them the tests are skipped. They submit registration requests, so they
only ever run against staging.
"""

from __future__ import annotations

import os
import re
from typing import Any

import httpx
import pytest
from dotenv import load_dotenv

from ebarimt_pos_sdk import (
    CreateMerchantRegistrationRequest,
    EbarimtApiClient,
    Environment,
    PosApiBusinessError,
    PosApiHttpError,
    create_api_settings,
)

load_dotenv()

_REQUIRED = (
    "CLIENT_ID",
    "USERNAME",
    "PASSWORD",
    "EBARIMT_API_KEY",
    "EBARIMT_POS_NO",
    "EBARIMT_REGISTERED_TIN",
)
_PATH = "/api/tpi/receipt/saveOprMerchants"

# A well-formed TIN that no taxpayer should hold, and a POS number that is not the operator's.
UNKNOWN_TIN = "00000000000"
UNKNOWN_POS_NO = "00000000"


def _env() -> dict[str, str]:
    missing = [name for name in _REQUIRED if not os.getenv(name)]
    if missing:
        pytest.skip(f"merchant registration needs {', '.join(missing)}")
    if os.getenv("EBARIMT_ENV", "staging").lower() != "staging":
        pytest.skip("merchant registration refusals are only captured on staging")
    return {name: os.environ[name] for name in _REQUIRED}


def _mask(text: str) -> str:
    """Hide the middle of every run of 8 or more digits (TINs, POS numbers)."""
    return re.sub(r"\d{8,}", lambda m: f"{m[0][:3]}{'*' * (len(m[0]) - 6)}{m[0][-3:]}", text)


def _refusal(pos_no: str, tin: str) -> tuple[httpx.Response, BaseException | None]:
    """Send one registration request; return eBarimt's raw response and what the SDK raised."""
    env = _env()
    captured: list[httpx.Response] = []

    def record(response: httpx.Response) -> None:
        # The token request goes through the same client; only keep this endpoint's response.
        if response.request.url.path == _PATH:
            response.read()
            captured.append(response)

    settings = create_api_settings(
        Environment.STAGING,
        client_id=env["CLIENT_ID"],
        username=env["USERNAME"],
        password=env["PASSWORD"],
        client_secret=os.getenv("CLIENT_SECRET"),
        api_key=env["EBARIMT_API_KEY"],
    )
    raised: BaseException | None = None
    # An injected client is used as given, so it carries the base URL itself.
    hooks = {"response": [record]}
    with httpx.Client(base_url=settings.base_url, event_hooks=hooks) as http:
        with EbarimtApiClient(settings, sync_client=http) as client:
            try:
                client.merchant_registration.create(
                    CreateMerchantRegistrationRequest(pos_no=pos_no, merchant_tins=[tin])
                )
            except (PosApiBusinessError, PosApiHttpError) as exc:
                raised = exc

    assert captured, "saveOprMerchants was not called"
    response = captured[-1]
    print(
        f"\nHTTP {response.status_code}\n{_mask(response.text)}\nSDK raised: {_mask(repr(raised))}"
    )
    return response, raised


def _assert_reported_as_refusal(response: httpx.Response, raised: BaseException | None) -> None:
    body: Any = response.json() if response.content else None
    assert raised is not None, (
        "eBarimt's answer was returned as a success; if it is a refusal, the mapping in "
        f"MerchantRegistrationResource._ensure_business_success is wrong: {_mask(response.text)}"
    )
    if isinstance(raised, PosApiBusinessError):
        assert response.is_success
        assert isinstance(body, dict)
        assert raised.status == body.get("status")


@pytest.mark.integration
def test_integration_merchant_registration_already_registered_tin() -> None:
    env = _env()
    response, raised = _refusal(env["EBARIMT_POS_NO"], env["EBARIMT_REGISTERED_TIN"])
    _assert_reported_as_refusal(response, raised)


@pytest.mark.integration
def test_integration_merchant_registration_unknown_tin() -> None:
    env = _env()
    response, raised = _refusal(env["EBARIMT_POS_NO"], UNKNOWN_TIN)
    _assert_reported_as_refusal(response, raised)


@pytest.mark.integration
def test_integration_merchant_registration_unknown_pos_no() -> None:
    env = _env()
    response, raised = _refusal(UNKNOWN_POS_NO, env["EBARIMT_REGISTERED_TIN"])
    _assert_reported_as_refusal(response, raised)
