from contextlib import asynccontextmanager
from datetime import datetime
from bson import ObjectId
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os

frontend_origin = os.getenv("FRONTEND_URL", "")
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if frontend_origin:
    allowed_origins.append(frontend_origin.rstrip("/"))
from agents.enrichment_agent import run_enrichment_cycle
from agents.outreach_agent import (
    prepare_outreach_for_lead,
    record_outreach_action,
    refresh_outreach_queue,
)
from agents.qualifier_agent import normalize_indian_phone, run_qualifier_cycle
from agents.scout_agent import run_scout_cycle
from db.mongo import expire_unanswered_leads, init_indexes, leads_col


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_indexes()
    expire_unanswered_leads()
    yield


app = FastAPI(title="Local Site Outreach Agents", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



class PhoneUpdatePayload(BaseModel):
    phone: str


class PitchUpdatePayload(BaseModel):
    pitch_message: str


class StatusUpdatePayload(BaseModel):
    status: str
    pitch_message: str | None = None


def serialize_lead(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    for dt_field in ("created_at", "updated_at", "contacted_at"):
        if isinstance(doc.get(dt_field), datetime):
            doc[dt_field] = doc[dt_field].isoformat()
    return doc


@app.get("/api/health")
def health():
    return {"ok": True, "total_leads": leads_col.count_documents({})}


@app.get("/api/leads")
def list_leads(status: str | None = None):
    query = {"status": status} if status and status != "ALL" else {}
    docs = list(leads_col.find(query).sort("updated_at", -1))
    return {"leads": [serialize_lead(d) for d in docs]}


@app.get("/api/leads/{lead_id}")
def get_single_lead(lead_id: str):
    if not ObjectId.is_valid(lead_id):
        raise HTTPException(status_code=400, detail="Invalid lead ID")
    lead = leads_col.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"lead": serialize_lead(lead)}


@app.post("/api/pipeline/run")
def trigger_pipeline(query: str | None = None):
    discovered = run_scout_cycle(custom_query=query)
    qualified = run_qualifier_cycle(limit=60)
    enriched_phones = run_enrichment_cycle(limit=20)
    refreshed = refresh_outreach_queue(limit=60)
    expired = expire_unanswered_leads()
    return {
        "discovered": discovered,
        "qualified": qualified,
        "enriched_phones": enriched_phones,
        "refreshed": refreshed,
        "expired_to_no_response": expired,
    }


@app.patch("/api/leads/{lead_id}/phone")
def set_lead_phone(lead_id: str, body: PhoneUpdatePayload):
    if not ObjectId.is_valid(lead_id):
        raise HTTPException(status_code=400, detail="Invalid lead ID")

    lead = leads_col.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    phone_digits = normalize_indian_phone(body.phone)
    if not phone_digits:
        raise HTTPException(status_code=400, detail="Enter a valid 10-digit Indian mobile number")

    lead_with_phone = {**lead, "phone": body.phone.strip(), "wa_phone": phone_digits}
    outreach_fields = prepare_outreach_for_lead(lead_with_phone)
    outreach_fields["phone"] = body.phone.strip()
    outreach_fields["phone_source"] = "manual"

    leads_col.update_one({"_id": ObjectId(lead_id)}, {"$set": outreach_fields})
    updated = leads_col.find_one({"_id": ObjectId(lead_id)})
    return {"lead": serialize_lead(updated)}


@app.patch("/api/leads/{lead_id}/pitch")
def update_lead_pitch(lead_id: str, body: PitchUpdatePayload):
    if not ObjectId.is_valid(lead_id):
        raise HTTPException(status_code=400, detail="Invalid lead ID")

    lead = leads_col.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    cleaned = body.pitch_message.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Pitch message cannot be empty")

    outreach_fields = prepare_outreach_for_lead(lead, custom_pitch=cleaned)
    leads_col.update_one({"_id": ObjectId(lead_id)}, {"$set": outreach_fields})
    updated = leads_col.find_one({"_id": ObjectId(lead_id)})
    return {"lead": serialize_lead(updated)}


@app.patch("/api/leads/{lead_id}/status")
def update_lead_status(lead_id: str, body: StatusUpdatePayload):
    try:
        updated = record_outreach_action(lead_id, body.status, body.pitch_message)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not updated:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"lead": serialize_lead(updated)}