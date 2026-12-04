# Integration Architecture: How Daava Fits Into Existing Systems

**Current Status:** Prototype with API-first design enabling future integrations

---

## Overview

Daava is built as a **standalone microservice** with clean API boundaries, designed to integrate with existing distributor infrastructure:

```
┌─────────────────────────────────────────────────────────────────────┐
│                       DISTRIBUTOR ECOSYSTEM                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────┐     │
│  │   ERP / DMS  │      │   WhatsApp   │      │  Accounting  │     │
│  │              │      │   Business   │      │   (Tally)    │     │
│  │  (Existing)  │      │     API      │      │              │     │
│  └───────┬──────┘      └───────┬──────┘      └──────▲───────┘     │
│          │                     │                     │              │
│          │ Ledger CSV          │ Webhooks            │ JSON         │
│          │ invoices            │ media               │ dossiers     │
│          ▼                     ▼                     │              │
│  ┌────────────────────────────────────────────────────────┐        │
│  │                      DAAVA                              │        │
│  │                                                         │        │
│  │  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐  │        │
│  │  │  Ingestion  │  │   Engine    │  │   Approval   │  │        │
│  │  │   Layer     │  │   (SIE)     │  │   Console    │  │        │
│  │  └─────────────┘  └─────────────┘  └──────────────┘  │        │
│  │                                                         │        │
│  └────────────────────────────────────────────────────────┘        │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Integration Points

### 1. WhatsApp Business API (INBOUND)

**Current:** Kapso webhook integration (sandbox tested)

**Production Path:**
```
Salesman WhatsApp      Kapso API        Daava Webhook
    Message      →   (HMAC-signed)  →  POST /webhooks/kapso
                                        └─► Async job queue
                                            └─► Process claim
```

**Adapters Needed for Other WhatsApp Providers:**
- Twilio WhatsApp API
- MessageBird
- Gupshup
- 360Dialog

**Implementation:** Webhook signature validation + message format mapping

**Code Location:** `backend/api/webhooks.py`

---

### 2. ERP / Distributor Management System (LEDGER DATA)

**Current:** CSV file upload

**Production Path:**
```
Distributor ERP       Export Adapter       Daava API
  (Tally, SAP)    →  CSV / JSON / SQL  →  POST /ledger/import
                                           └─► Validate schema
                                               └─► Load into rules engine
```

**Supported Formats:**
- ✅ CSV (line-numbered error reporting)
- 🔜 Excel (XLSX parser)
- 🔜 Direct database connection (SQL query)
- 🔜 REST API polling (periodic sync)

**Integration Adapters Needed:**
- **Tally ERP:** Export invoice ledger → CSV
- **SAP Business One:** Database query → JSON
- **Busy Accounting:** Report export → CSV
- **Custom DMS:** REST API → Daava format

**Schema:** `InvoiceLineItem` (Pydantic model, versioned)

**Code Location:** `backend/ingestion/ledger_csv.py`

---

### 3. PDF Document Storage (CIRCULARS, INVOICES)

**Current:** File upload via API

**Production Path:**
```
Brand Circular PDF    Document Store      Daava API
  (Email, Drive)   →  S3 / SharePoint → POST /circulars/extract
                                         └─► Parse + verify evidence
                                             └─► Load scheme rules
```

**Integrations Needed:**
- **Email:** Parse attachments from brand emails
- **Google Drive / Dropbox:** Webhook on new PDF
- **SharePoint:** Document library sync
- **S3:** Direct upload + pre-signed URL

**Code Location:** `backend/ingestion/pdf.py`, `backend/extraction/circular.py`

---

### 4. Approval Workflow (OUTBOUND)

**Current:** Standalone web console

**Production Path:**
```
Daava Dossier    →    Approval System    →    Accountant
  (JSON)              (Webhook / API)         (Email / SMS / Slack)
                                                      ↓
                                                 Approve/Reject
                                                      ↓
                                              POST /claims/{id}/approve
```

**Integration Options:**

**A) Embedded Console:**
- Daava web UI embedded in DMS iframe
- SSO authentication
- Role-based access control

**B) Webhook Notifications:**
- Daava sends `claim.pending_approval` webhook
- DMS/ERP shows notification
- Callback URL for approve/reject

**C) Email/SMS Approval:**
- Daava sends email with approve link
- Signed URL with expiry
- One-click approve (audit logged)

**Code Location:** `backend/api/console_api.py`

---

### 5. Accounting System (CREDIT NOTE)

**Current:** JSON export only

**Production Path:**
```
Approved Claim   →    Export Adapter    →    Accounting System
  Dossier             (XML / JSON)           (Tally, SAP)
                                                     ↓
                                             Credit Note Created
                                                     ↓
                                             POST /claims/{id}/credited
```

**Formats:**
- **Tally XML:** Generate Tally-compatible XML for voucher import
- **JSON API:** REST call to accounting system
- **CSV Export:** Batch export for manual import

**Schema:** `ClaimDossier` → Accounting voucher format

**Future:** Bi-directional sync (track when credit note is actually paid)

---

## API Surface

### Core Endpoints (Already Built)

| Endpoint | Method | Purpose | Integration Point |
|---|---|---|---|
| `/webhooks/kapso` | POST | WhatsApp message ingestion | Kapso webhook |
| `/ledger/import` | POST | ERP ledger upload | DMS export |
| `/circulars/extract` | POST | Scheme circular processing | Brand email/drive |
| `/claims` | GET | List all claims | DMS dashboard |
| `/claims/{id}` | GET | Claim detail | Approval workflow |
| `/claims/{id}/approve` | POST | Human approval | Approver action |
| `/claims/{id}/reject` | POST | Human rejection | Approver action |
| `/claims/{id}/dossier` | GET | Export dossier JSON | Accounting system |
| `/claims/{id}/trace` | GET | Audit trail | Compliance |

### Future Integration Endpoints

| Endpoint | Purpose | Integration Point |
|---|---|---|
| `/webhooks/twilio` | Twilio WhatsApp webhook | Alt WhatsApp provider |
| `/webhooks/dms` | Callback from DMS approval | Approval workflow |
| `/export/tally-xml` | Tally credit note format | Accounting integration |
| `/sync/erp` | Bi-directional sync | ERP real-time |
| `/auth/sso` | Single sign-on | Enterprise deployment |

---

## Deployment Scenarios

### Scenario 1: Standalone SaaS

```
Distributor → WhatsApp → Daava Cloud → Approver Web Console
                             ↓
                        Tally Export (manual)
```

**Pros:** Fastest deployment, no IT integration  
**Cons:** Manual export to accounting  
**Target:** Small distributors (5-20 claims/month)

---

### Scenario 2: DMS Plugin

```
Distributor → WhatsApp → Daava API → DMS (Bizom, BeatRoute)
                                        ↓
                                   Approver sees claim in DMS
                                        ↓
                                   Auto-sync to accounting
```

**Pros:** Seamless workflow, embedded approvals  
**Cons:** Requires DMS partnership  
**Target:** Medium distributors using existing DMS

---

### Scenario 3: ERP-Integrated

```
Distributor → WhatsApp → Daava API ←→ ERP (Tally, SAP)
                                   ↓
                              Auto-create credit note
                                   ↓
                              Approver email notification
```

**Pros:** Fully automated financial flow  
**Cons:** Complex ERP integration  
**Target:** Large distributors (50+ claims/month)

---

## Security & Compliance

### Authentication Options

1. **API Keys** (current): Simple, good for prototypes
2. **OAuth 2.0**: Industry-standard for SaaS integrations
3. **HMAC Signatures**: For webhook verification (already implemented)
4. **SSO (SAML/OIDC)**: Enterprise requirement

### Data Privacy

- **PII Handling:** Phone numbers, party names stored encrypted
- **Financial Data:** Audit logs are tamper-evident (hash chain)
- **Secrets:** Never logged or exposed in traces

### Compliance

- **Audit Trail:** Every state transition logged
- **Approval Proof:** Dossier version + approver ID + timestamp
- **Data Retention:** Configurable (default: 7 years for financial records)

---

## Migration Path: Existing VipraTech Customers

**Challenge:** VipraTech Claim Recovery already deployed at some distributors

**Integration Strategy:**

```
Phase 1: Parallel Run
   VipraTech (existing) ───► Claims processed as before
   Daava (pilot)        ───► 10% of claims via WhatsApp
                             ↓
                        Compare results
                             ↓
Phase 2: Gradual Migration
   VipraTech handles Tally exports
   Daava handles WhatsApp + voice + photos
                             ↓
Phase 3: Full Replacement
   Daava handles everything
   VipraTech deprecated
```

**Key:** Export Daava dossiers in VipraTech-compatible format during transition

---

## Technical Stack for Integrations

### Message Queue (for async processing)
- **Current:** SQLite job queue (single-instance)
- **Production:** Redis / RabbitMQ / AWS SQS

### File Storage (for PDFs, photos)
- **Current:** Local filesystem
- **Production:** S3 / Azure Blob / GCS

### Database (for claims persistence)
- **Current:** SQLite
- **Production:** PostgreSQL / MySQL

### Deployment
- **Current:** uvicorn (dev server)
- **Production:** Docker + Kubernetes / AWS ECS / Railway

---

## Proof Points for Judges

**Question:** "How would this integrate with existing systems?"

**Answer:**
1. **API-first design:** All endpoints RESTful, documented
2. **Standard formats:** CSV, JSON, PDF (not proprietary)
3. **Webhook-based:** Push model, no polling
4. **Adapter pattern:** Easy to add new ERP/DMS connectors
5. **Already tested:** Kapso webhook working (live sandbox test Dec 3)

**Evidence:**
- OpenAPI schema: `GET /schemas` endpoint
- Working webhook: `backend/api/webhooks.py` (HMAC-verified)
- Pydantic models: Versioned JSON schemas
- Architecture doc: This file

---

## Roadmap: 6-Month Integration Plan

### Month 1-2: Foundation
- [ ] PostgreSQL migration (from SQLite)
- [ ] Redis job queue (from in-process)
- [ ] S3 file storage (from local)
- [ ] Docker deployment

### Month 3-4: ERP Integrations
- [ ] Tally XML export adapter
- [ ] SAP Business One connector
- [ ] Excel ledger import
- [ ] Database direct-connect

### Month 5-6: DMS Partnerships
- [ ] Bizom plugin API
- [ ] BeatRoute integration
- [ ] FieldAssist connector
- [ ] Embedded console (iframe)

---

## Conclusion

**Current State:** Daava is a **working prototype** with clean API boundaries

**Integration Story:** Standard REST APIs, webhook-based, adapter-ready

**Production Path:** 3-6 months of integration engineering per customer type

**Judge Message:** "We built the core intelligence; adapters are straightforward engineering"

**Evidence:** Working Kapso webhook, documented API, versioned schemas

---

**For Judges:** This is not vaporware. The core works. Integration is the next step, not a research problem.
