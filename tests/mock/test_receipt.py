import datetime

import httpx
import pytest
import respx

from ebarimt_pos_sdk import (
    CreateReceiptRequest,
    DeleteReceiptRequest,
    EbarimtRestClient,
    Item,
    PosApiDecodeError,
    PosApiValidationError,
    RestClientSettings,
    SubReceipt,
    TaxType,
)

from ..data.receipt import SUCCESS_RESPONSE
from ..helpers import BASE_REST_URL

create_receipt_payload = CreateReceiptRequest(
    branch_no="001",
    total_amount=1000,
    merchant_tin="12345678901",
    pos_no="001",
    type="B2C_RECEIPT",
    bill_id_suffix="01",
    receipts=[
        SubReceipt(
            total_amount=1000,
            tax_type="VAT_ABLE",
            merchant_tin="12345678901",
            items=[
                Item(
                    name="Bread",
                    bar_code="19059010880001",
                    measure_unit="senlovesfits",
                    qty=1,
                    unit_price=1000,
                    total_amount=1000,
                )
            ],
        )
    ],
)

delete_receipt_payload = DeleteReceiptRequest(
    id="1234567890123412319237123123",
    date=datetime.datetime.now(),
)
DECODE_ERROR_RECEIPT_SUCCESS_RESPONSE = httpx.Response(200, text="Decode error")


@pytest.mark.asyncio
@respx.mock
async def test_receipt_create_async_ok() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    route = respx.post(f"{base_url}/rest/receipt").mock(
        return_value=httpx.Response(
            200,
            json=SUCCESS_RESPONSE,
        )
    )

    async with EbarimtRestClient(settings) as client:
        payload = create_receipt_payload

        resp = await client.receipt.acreate(payload)
        assert resp.status == "SUCCESS"
        assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_receipt_delete_async_ok() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    route = respx.delete(f"{base_url}/rest/receipt").mock(
        return_value=httpx.Response(
            200,
            json={"status": "SUCCESS"},
        )
    )

    async with EbarimtRestClient(settings) as client:
        payload = DeleteReceiptRequest(
            id="1234567890123412319237123123",
            date=datetime.datetime.now(),
        )
        resp = await client.receipt.adelete(payload)
        assert resp is None
        assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_receipt_delete_async_empty_response_ok() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    route = respx.delete(f"{base_url}/rest/receipt").mock(return_value=httpx.Response(204))

    async with EbarimtRestClient(settings) as client:
        resp = await client.receipt.adelete(delete_receipt_payload)
        assert resp is None
        assert route.called


@respx.mock
def test_receipt_create_sync_ok() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    route = respx.post(f"{base_url}/rest/receipt").mock(
        return_value=httpx.Response(
            200,
            json=SUCCESS_RESPONSE,
        )
    )

    client = EbarimtRestClient(settings)

    payload = create_receipt_payload

    resp = client.receipt.create(payload)
    assert resp.status == "SUCCESS"
    assert route.called


@respx.mock
def test_receipt_create_sync_validation_error() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    route = respx.post(f"{base_url}/rest/receipt").mock(
        return_value=DECODE_ERROR_RECEIPT_SUCCESS_RESPONSE
    )

    client = EbarimtRestClient(settings)

    payload = {
        "receipts": [
            {
                "totalAmount": 1000,
                "taxType": "VAT_ABLE",
                "merchantTin": "12345678901",
                "items": [
                    {
                        "name": "Bread",
                        "barCode": "19059010880001",
                        "measureUnit": "senlovesfits",
                        "qty": 1,
                        "unitPrice": 1000,
                        "totalAmount": 1000,
                    }
                ],
            }
        ],
    }

    with pytest.raises(PosApiValidationError):
        client.receipt.create(payload)
        assert route.called


@respx.mock
def test_receipt_create_sync_decode_error() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    respx.post(f"{base_url}/rest/receipt").mock(return_value=DECODE_ERROR_RECEIPT_SUCCESS_RESPONSE)

    client = EbarimtRestClient(settings)

    payload = {
        "branchNo": "001",
        "totalAmount": 1000,
        "merchantTin": "12345678901",
        "posNo": "001",
        "type": "B2C_RECEIPT",
        "billIdSuffix": "01",
        "receipts": [
            {
                "totalAmount": 1000,
                "taxType": "VAT_ABLE",
                "merchantTin": "12345678901",
                "items": [
                    {
                        "name": "Bread",
                        "barCode": "19059010880001",
                        "measureUnit": "senlovesfits",
                        "qty": 1,
                        "unitPrice": 1000,
                        "totalAmount": 1000,
                    }
                ],
            }
        ],
    }

    with pytest.raises(PosApiDecodeError):
        client.receipt.create(payload)


@respx.mock
def test_receipt_delete_sync_ok() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    route = respx.delete(f"{base_url}/rest/receipt").mock(
        return_value=httpx.Response(
            200,
            json={"status": "SUCCESS"},
        )
    )

    with EbarimtRestClient(settings) as client:
        resp = client.receipt.delete(delete_receipt_payload)
        assert resp is None
        assert route.called


@respx.mock
def test_receipt_delete_sync_empty_response_ok() -> None:
    base_url = BASE_REST_URL
    settings = RestClientSettings(base_url=base_url)

    route = respx.delete(f"{base_url}/rest/receipt").mock(return_value=httpx.Response(200))

    with EbarimtRestClient(settings) as client:
        resp = client.receipt.delete(delete_receipt_payload)
        assert resp is None
        assert route.called


# --------------------------
# Validator edge cases
# --------------------------

from pydantic import ValidationError  # noqa: E402


@pytest.mark.parametrize("bad_value", [0, -1, -0.5])
def test_item_validate_positive_rejects_non_positive_qty(bad_value: float) -> None:
    with pytest.raises(ValidationError, match="Must be greater than 0"):
        Item(
            name="Bread",
            measure_unit="ea",
            qty=bad_value,
            unit_price=1000,
            total_amount=1000,
        )


@pytest.mark.parametrize("bad_value", [0, -1, -0.5])
def test_item_validate_positive_rejects_non_positive_unit_price(bad_value: float) -> None:
    with pytest.raises(ValidationError, match="Must be greater than 0"):
        Item(
            name="Bread",
            measure_unit="ea",
            qty=1,
            unit_price=bad_value,
            total_amount=1000,
        )


def test_sub_receipt_validate_items_not_empty_rejects_empty_list() -> None:
    with pytest.raises(ValidationError, match="items must not be empty"):
        SubReceipt(
            total_amount=1000,
            tax_type="VAT_ABLE",
            merchant_tin="12345678901",
            items=[],
        )


def _sub_receipt(tax_type: object) -> SubReceipt:
    return SubReceipt(
        total_amount=1000,
        tax_type=tax_type,  # type: ignore[arg-type]
        merchant_tin="12345678901",
        items=[Item(name="Bread", measure_unit="pcs", qty=1, unit_price=1000, total_amount=1000)],
    )


# The four values the POS lists in its 400 for a bad receipts.taxType (#120).
POS_RECEIPT_TAX_TYPES = ["VAT_ABLE", "VAT_FREE", "VAT_ZERO", "NOT_VAT"]


@pytest.mark.parametrize("wire", POS_RECEIPT_TAX_TYPES)
def test_sub_receipt_tax_type_wire_values(wire: str) -> None:
    for tax_type in (TaxType[wire], wire):
        dumped = _sub_receipt(tax_type).model_dump(mode="json", by_alias=True)
        assert dumped["taxType"] == wire


def test_tax_type_members_serialise_to_pos_values() -> None:
    # NO_VAT is the getProductTaxCode spelling; every other member is a receipt value.
    receipt_members = [m for m in TaxType if m is not TaxType.NO_VAT]
    assert [m.value for m in receipt_members] == POS_RECEIPT_TAX_TYPES
    assert TaxType.NO_VAT.value == "NO_VAT"


def test_sub_receipt_rejects_unknown_tax_type() -> None:
    with pytest.raises(ValueError):
        _sub_receipt("VAT_NONE")


def _receipt_dict(**overrides: object) -> dict[str, object]:
    payload = create_receipt_payload.model_dump(mode="json", by_alias=True, exclude_none=True)
    payload.update(overrides)
    return payload


def _with_sub_receipt(**overrides: object) -> dict[str, object]:
    payload = _receipt_dict()
    payload["receipts"][0].update(overrides)  # type: ignore[index]
    return payload


@pytest.mark.parametrize(
    "payload",
    [
        _receipt_dict(merchantTin="1234567890"),
        _receipt_dict(merchantTin="1234567890a"),
        _receipt_dict(merchantTin="123456789012"),
        _receipt_dict(customerTin="123"),
        _with_sub_receipt(merchantTin="УБ12345678"),
        _with_sub_receipt(customerTin="123"),
    ],
)
@respx.mock
def test_receipt_create_rejects_malformed_tin_before_sending(payload: dict[str, object]) -> None:
    route = respx.post(f"{BASE_REST_URL}/rest/receipt")

    with EbarimtRestClient(RestClientSettings(base_url=BASE_REST_URL)) as client:
        with pytest.raises(PosApiValidationError) as excinfo:
            client.receipt.create(payload)

    assert excinfo.value.stage == "request"
    assert not route.called


@pytest.mark.parametrize(
    "payload",
    [
        _receipt_dict(merchantTin="12345678901234"),
        _receipt_dict(customerTin="37900846788"),
        _receipt_dict(customerTin=""),
        _receipt_dict(customerTin=None),
        _with_sub_receipt(merchantTin="12345678901234", customerTin=""),
    ],
)
def test_receipt_request_accepts_well_formed_tins(payload: dict[str, object]) -> None:
    CreateReceiptRequest.model_validate(payload)


@respx.mock
def test_receipt_response_tins_are_not_format_checked() -> None:
    body = {**SUCCESS_RESPONSE, "merchantTin": "odd", "customerTin": "also-odd"}
    body["receipts"] = [{**body["receipts"][0], "merchantTin": "odd"}]
    respx.post(f"{BASE_REST_URL}/rest/receipt").mock(return_value=httpx.Response(200, json=body))

    with EbarimtRestClient(RestClientSettings(base_url=BASE_REST_URL)) as client:
        response = client.receipt.create(create_receipt_payload)

    assert response.merchant_tin == "odd"
    assert response.customer_tin == "also-odd"
    assert response.receipts[0].merchant_tin == "odd"
