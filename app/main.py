from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

app = FastAPI(title="API Provider Demo", version="0.1.0")
v1 = FastAPI(title="Customer API", version="1.0.0")
v2 = FastAPI(title="Customer API", version="2.0.0")


class CustomerV1(BaseModel):
    id: int
    name: str


class CustomerV2(BaseModel):
    id: int
    full_name: str


class ContactPreviewV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: Literal["email", "sms"] = "email"


class ContactPreviewV2(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: Literal["email", "sms"]


class ContactPreview(BaseModel):
    customer_id: int
    channel: Literal["email", "sms"]
    delivered: Literal[False] = False


class CustomerSummary(BaseModel):
    customer_id: int
    summary: str


class PreferencesV1(BaseModel):
    revision: int


class PreferencesV2(BaseModel):
    revision: str


class Capabilities(BaseModel):
    channels: list[Literal["email", "sms"]]


def check_customer(customer_id: int) -> None:
    if customer_id != 1:
        raise HTTPException(status_code=404, detail="Customer not found")


@v1.get("/customers/{customer_id}", response_model=CustomerV1)
def get_customer_v1(customer_id: int) -> CustomerV1:
    check_customer(customer_id)
    return CustomerV1(id=customer_id, name="Demo Customer")


@v2.get("/customers/{customer_id}", response_model=CustomerV2)
def get_customer_v2(customer_id: int) -> CustomerV2:
    check_customer(customer_id)
    return CustomerV2(id=customer_id, full_name="Demo Customer")


@v1.get("/customers/{customer_id}/summary", response_model=CustomerSummary)
def get_customer_summary(customer_id: int) -> CustomerSummary:
    check_customer(customer_id)
    return CustomerSummary(customer_id=customer_id, summary="Synthetic customer summary")


@v1.post("/customers/{customer_id}/contact-preview", response_model=ContactPreview)
def preview_contact_v1(customer_id: int, request: ContactPreviewV1) -> ContactPreview:
    check_customer(customer_id)
    return ContactPreview(customer_id=customer_id, channel=request.channel)


@v2.post("/customers/{customer_id}/contact-preview", response_model=ContactPreview)
def preview_contact_v2(customer_id: int, request: ContactPreviewV2) -> ContactPreview:
    check_customer(customer_id)
    return ContactPreview(customer_id=customer_id, channel=request.channel)


@v1.get("/customers/{customer_id}/preferences", response_model=PreferencesV1)
def get_preferences_v1(customer_id: int) -> PreferencesV1:
    check_customer(customer_id)
    return PreferencesV1(revision=1)


@v2.get("/customers/{customer_id}/preferences", response_model=PreferencesV2)
def get_preferences_v2(customer_id: int) -> PreferencesV2:
    check_customer(customer_id)
    return PreferencesV2(revision="rev-1")


@v2.get("/capabilities", response_model=Capabilities)
def get_capabilities() -> Capabilities:
    return Capabilities(channels=["email", "sms"])


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.mount("/v1", v1)
app.mount("/v2", v2)
