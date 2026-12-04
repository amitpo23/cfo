"""
Financial Operations Routes
נתיבי API לפעולות פיננסיות - חשבוניות, תשלומים, הסכמים
"""
from datetime import date, datetime
from typing import Optional, List
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, Body, Header
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from ..dependencies import get_db, get_current_org_id, require_admin
from ...services.invoice_service import (
    InvoiceService, DocumentType, InvoiceStatus, ExpenseCategory
)
from ...services.document_issuance_service import (
    DocumentIssuanceService, ISSUABLE_DOCUMENT_TYPES
)
from ...services.payment_request_service import (
    PaymentRequestService, PaymentRequestStatus, PaymentMethod, RecurringFrequency
)
from ...services.agreement_cashflow_service import (
    AgreementCashFlowService, AgreementNotFoundError, ProviderAccessDisabledError,
    InvoiceSyncError, AgreementType, AgreementStatus, BillingCycle, CashFlowType
)

from ...services.sumit_request_budget import SumitRequestBudgetError
from ..approved_actions import approved_provider_action, require_durable_adapter

router = APIRouter(prefix="/financial", tags=["Financial Operations"])


# ==================== Pydantic Models ====================

# Invoice Models
class InvoiceItemRequest(BaseModel):
    """פריט בחשבונית"""
    description: str = Field(..., description="תיאור הפריט")
    quantity: float = Field(..., gt=0, description="כמות")
    unit_price: float = Field(..., ge=0, description="מחיר ליחידה")
    vat_rate: Optional[float] = Field(default=None, ge=0, description="שיעור מע\"מ; ריק = השיעור החוקי לתאריך המסמך")
    discount: float = Field(default=0, ge=0, description="הנחה")


class CreateInvoiceRequest(BaseModel):
    """יצירת חשבונית"""
    customer_id: str = Field(..., description="מזהה לקוח")
    customer_name: str = Field(..., description="שם לקוח")
    customer_email: Optional[str] = Field(None, description="אימייל")
    customer_address: Optional[str] = Field(None, description="כתובת")
    items: List[InvoiceItemRequest] = Field(..., description="פריטים")
    document_type: str = Field(default="invoice", description="סוג מסמך")
    issue_date: Optional[str] = Field(None, description="תאריך הפקה")
    due_date: Optional[str] = Field(None, description="תאריך לתשלום")
    notes: Optional[str] = Field(None, description="הערות")
    send_to_sumit: bool = Field(default=True, description="שליחה ל-SUMIT")
    send_email: bool = Field(default=False, description="שליחת המסמך במייל ללקוח")


class ReceivedInvoiceRequest(BaseModel):
    """קליטת חשבונית ספק"""
    vendor_name: str
    vendor_id: Optional[str] = None
    invoice_number: str
    amount: float
    vat_amount: float
    total: float
    issue_date: str
    due_date: str
    description: str
    category: str = "general"
    record_in_sumit: bool = True


# Payment Models
class PaymentRequestModel(BaseModel):
    """בקשת תשלום"""
    customer_id: str
    customer_name: str
    customer_email: str
    customer_phone: Optional[str] = None
    amount: float = Field(..., gt=0)
    description: str
    invoice_id: Optional[str] = None
    allowed_methods: Optional[List[str]] = None
    expires_in_days: int = 30
    installments_allowed: bool = False
    max_installments: int = 12


class ProcessPaymentRequest(BaseModel):
    """עיבוד תשלום"""
    payment_method: str
    card_details: Optional[dict] = None
    installments: int = 1


class StandingOrderRequest(BaseModel):
    """הוראת קבע"""
    customer_id: str
    customer_name: str
    amount: float = Field(..., gt=0)
    frequency: str
    card_details: dict
    description: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class PaymentDemandRequest(BaseModel):
    """דרישת תשלום"""
    customer_id: str
    customer_name: str
    amount: float
    due_date: str
    description: str
    related_invoices: Optional[List[str]] = None
    payment_methods: Optional[List[dict]] = None


# Agreement Models
class AgreementRequest(BaseModel):
    """הסכם"""
    customer_id: str
    customer_name: str
    agreement_type: str
    title: str
    total_value: float
    billing_cycle: str
    start_date: str
    end_date: Optional[str] = None
    description: str = ""
    auto_renew: bool = False
    payment_terms_days: int = 30
    milestones: Optional[List[dict]] = None


class AgreementUpdateRequest(BaseModel):
    """Editable agreement fields only; identity, status and ledger totals are not."""
    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = Field(None, max_length=5000)
    total_value: Optional[float] = Field(None, ge=0)
    billing_cycle: Optional[BillingCycle] = None
    end_date: Optional[date] = None
    auto_renew: Optional[bool] = None
    payment_terms_days: Optional[int] = Field(None, ge=0, le=365)
    notes: Optional[str] = Field(None, max_length=5000)

    @model_validator(mode="before")
    @classmethod
    def _no_null_for_required(cls, data):
        if isinstance(data, dict):
            bad = [k for k, v in data.items() if v is None and k not in ("end_date", "notes")]
            if bad:
                raise ValueError(f"null not allowed for: {sorted(bad)}")
        return data


class CashFlowEntryRequest(BaseModel):
    """רשומת תזרים"""
    amount: float
    date: str
    flow_type: str
    category: str
    description: str
    probability: float = 1.0


class ForecastRequest(BaseModel):
    """בקשת תחזית"""
    historical_months: int = 12
    forecast_months: int = 6
    method: str = "exponential_smoothing"


# ==================== Invoice Endpoints ====================

@router.post("/invoices")
@approved_provider_action('document_issue', 'financial_operations.create_invoice', allow_local_draft=True)
async def create_invoice(
    request: CreateInvoiceRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """יצירת חשבונית"""
    service = DocumentIssuanceService(db, organization_id=org_id)
    try:
        return {"status": "success", "data": await service.create_document(
            document_type=request.document_type,
            customer_id=request.customer_id,
            customer_name=request.customer_name,
            recipient_email=request.customer_email,
            items=[item.model_dump() for item in request.items],
            issue_date=date.fromisoformat(request.issue_date) if request.issue_date else None,
            due_date=date.fromisoformat(request.due_date) if request.due_date else None,
            notes=request.notes,
            send_to_sumit=request.send_to_sumit,
            send_email=bool(request.send_email and request.send_to_sumit),
        )}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/invoices/{invoice_id}/issue")
async def issue_invoice(
    invoice_id: str,
    send_email: bool = True,
    db: Session = Depends(get_db)
):
    """הפקת חשבונית ב-SUMIT"""
    require_durable_adapter()
    service = InvoiceService(db)
    return await service.issue_invoice_to_sumit(invoice_id, send_email)


# ==================== Document Issuance (all types) ====================
# כל סוגי המסמכים נתמכים דרך אותו שירות: חשבונית/קבלה/חשבונית עסקה/הצעת מחיר/
# הזמנה/הזמנת רכש/הזמנת עבודה/תעודת משלוח/זיכוי. נחשפים כאן באופן מפורש.

DOCUMENT_TYPE_LABELS = {
    "invoice": "חשבונית מס",
    "receipt": "קבלה",
    "invoice_receipt": "חשבונית מס קבלה",
    "proforma": "חשבונית עסקה",
    "quote": "הצעת מחיר",
    "order": "הזמנה",
    "purchase_order": "הזמנת רכש",
    "work_order": "הזמנת עבודה",
    "delivery_note": "תעודת משלוח",
    "credit_note": "חשבונית זיכוי",
}


class DocumentPaymentRequest(BaseModel):
    """תקבול צ'ק/מזומן הנרשם על המסמך בעת ההפקה (לא כרטיס אשראי — זה זורם
    דרך charge_customer בנפרד)."""
    method: str = Field(..., description="'cash' או 'cheque'")
    amount: float = Field(..., gt=0)
    bank_number: Optional[int] = None
    branch_number: Optional[int] = None
    account_number: Optional[str] = None
    cheque_number: Optional[str] = None
    due_date: Optional[str] = None


class CreateDocumentRequest(BaseModel):
    """הוצאת מסמך מכל סוג (חשבונית/הצעת מחיר/הזמנה/תעודת משלוח/זיכוי וכו')."""
    document_type: str = Field(..., description="סוג מסמך (ראה /financial/documents/types)")
    customer_id: str = Field(..., description="מזהה לקוח/ספק")
    customer_name: str = Field(..., description="שם לקוח/ספק")
    customer_email: Optional[str] = None
    customer_address: Optional[str] = None
    customer_tax_id: Optional[str] = Field(default=None, description="ח.פ / ע.מ של הלקוח (9 ספרות)")
    items: List[InvoiceItemRequest] = Field(..., description="פריטים")
    prices_include_vat: bool = Field(default=False, description="מחירי השורות כוללים מע\"מ")
    recipient_email: Optional[str] = Field(default=None, description="כתובת לשליחה במקום מייל הלקוח")
    issue_date: Optional[str] = None
    due_date: Optional[str] = None
    notes: Optional[str] = None
    send_to_sumit: bool = Field(default=True, description="הפקה ב-SUMIT")
    send_email: bool = Field(default=False, description="שליחת המסמך במייל ללקoח")
    original_invoice_id: Optional[int] = Field(
        default=None,
        description="מסמך זיכוי בלבד: מזהה המסמך המקורי המזוכה. מקטין את יתרתו.",
    )
    payments: Optional[List[DocumentPaymentRequest]] = Field(
        default=None, description="תקבולי צ'ק/מזומן להצמדה למסמך (invoice_receipt/receipt)",
    )


class SendExistingDocumentRequest(BaseModel):
    recipient_email: Optional[str] = None
    subject: Optional[str] = None
    message: Optional[str] = None


class CancelDocumentRequest(BaseModel):
    reason: Optional[str] = None


@router.get("/documents/types")
async def list_document_types():
    """כל סוגי המסמכים שניתן להפיק מהמערכת (מול SUMIT)."""
    return {
        "status": "success",
        "data": [{"value": v, "label": l} for v, l in ISSUABLE_DOCUMENT_TYPES.items()],
    }


@router.get("/documents")
async def list_documents(
    status: Optional[str] = None,
    document_type: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """רשימת מסמכים שהופקו/נוצרו מתוך רצף ונשמרו ב-DB."""
    service = DocumentIssuanceService(db, organization_id=org_id)
    try:
        return {"status": "success", "data": service.list_documents(
            status=status,
            document_type=document_type,
            limit=limit,
        )}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/documents")
@approved_provider_action('document_issue', 'financial_operations.create_document', allow_local_draft=True)
async def create_document(
    request: CreateDocumentRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """הוצאת מסמך מכל סוג. אותו זרימה כמו חשבונית — נשמר מקומית ומופק ב-SUMIT."""
    service = DocumentIssuanceService(db, organization_id=org_id)
    try:
        return {"status": "success", "data": await service.create_document(
            document_type=request.document_type,
            customer_id=request.customer_id,
            customer_name=request.customer_name,
            recipient_email=request.customer_email,
            items=[it.model_dump() for it in request.items],
            issue_date=date.fromisoformat(request.issue_date) if request.issue_date else None,
            due_date=date.fromisoformat(request.due_date) if request.due_date else None,
            notes=request.notes,
            send_to_sumit=request.send_to_sumit,
            send_email=request.send_email,
            send_to_email=request.recipient_email,
            customer_tax_id=request.customer_tax_id,
            prices_include_vat=request.prices_include_vat,
            original_invoice_id=request.original_invoice_id,
            payments=[p.model_dump() for p in request.payments] if request.payments else None,
        )}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/documents/{document_id}/schedule-next")
async def schedule_next_occurrence(
    document_id: int,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """שכפול מסמך קיים שהופק ב-SUMIT להתרחשות המתוזמנת הבאה שלו.
    זהו היקף היכולת האמיתי של /scheduleddocuments/documents/createfromdocument/
    ב-SUMIT — שכפול לפי DocumentID קיים, לא תזמון לפי תאריך מותאם אישית."""
    service = DocumentIssuanceService(db, organization_id=org_id)
    try:
        return {"status": "success", "data": await service.create_scheduled_occurrence(document_id)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/documents/{document_id}/send")
async def send_existing_document(
    document_id: int,
    request: SendExistingDocumentRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """שליחה חוזרת של מסמך שכבר הופק ב-SUMIT דרך רצף."""
    service = DocumentIssuanceService(db, organization_id=org_id)
    try:
        return {"status": "success", "data": await service.send_document(
            document_id,
            recipient_email=request.recipient_email,
            subject=request.subject,
            message=request.message,
        )}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/documents/{document_id}/cancel")
@approved_provider_action('document_issue', 'financial_operations.cancel_existing_document', target_key='document_id')
async def cancel_existing_document(
    document_id: int,
    request: CancelDocumentRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """ביטול מסמך ב-SUMIT ועדכון הסטטוס אצלנו."""
    service = DocumentIssuanceService(db, organization_id=org_id)
    try:
        return {"status": "success", "data": await service.cancel_document(
            document_id,
            reason=request.reason,
        )}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/invoices/{invoice_id}/payment-link")
async def create_invoice_payment_link(
    invoice_id: int,
    approval_id: Optional[int] = Header(None, alias="X-Rezef-Approval-Id"),
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
    _actor=Depends(require_admin),
):
    """Compatibility entry point to the same durable collection request."""
    from ...services.ai_chat_tools import _create_payment_link
    try:
        return {"status":"success", "data":await _create_payment_link(
            db, org_id, invoice_id=invoice_id, approval_id=approval_id)}
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/invoices/receive")
async def receive_invoice(
    request: ReceivedInvoiceRequest,
    db: Session = Depends(get_db)
):
    """קליטת חשבונית ספק"""
    service = InvoiceService(db)
    
    invoice = await service.receive_supplier_invoice(
        vendor_name=request.vendor_name,
        vendor_id=request.vendor_id,
        invoice_number=request.invoice_number,
        amount=request.amount,
        vat_amount=request.vat_amount,
        total=request.total,
        issue_date=date.fromisoformat(request.issue_date),
        due_date=date.fromisoformat(request.due_date),
        description=request.description,
        category=ExpenseCategory(request.category)
    )
    
    if request.record_in_sumit:
        await service.record_expense_to_sumit(invoice.received_invoice_id)
    
    return invoice


@router.get("/invoices")
async def list_invoices(
    customer_id: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """רשימת חשבוניות"""
    service = InvoiceService(db)
    
    status_enum = InvoiceStatus(status) if status else None
    from_dt = date.fromisoformat(from_date) if from_date else None
    to_dt = date.fromisoformat(to_date) if to_date else None
    
    return await service.list_invoices(
        customer_id=customer_id,
        status=status_enum,
        from_date=from_dt,
        to_date=to_dt
    )


@router.get("/invoices/received")
async def list_received_invoices(
    vendor_name: Optional[str] = None,
    category: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """רשימת חשבוניות שהתקבלו"""
    service = InvoiceService(db)
    
    cat_enum = ExpenseCategory(category) if category else None
    from_dt = date.fromisoformat(from_date) if from_date else None
    to_dt = date.fromisoformat(to_date) if to_date else None
    
    return await service.list_received_invoices(
        supplier_id=vendor_name,
        category=cat_enum,
        from_date=from_dt,
        to_date=to_dt
    )


@router.post("/invoices/{invoice_id}/cancel")
async def cancel_invoice(
    invoice_id: str,
    reason: str = "",
    db: Session = Depends(get_db)
):
    """ביטול חשבונית"""
    require_durable_adapter()
    service = InvoiceService(db)
    return await service.cancel_invoice(invoice_id, reason)


@router.post("/invoices/{invoice_id}/credit-note")
async def create_credit_note(
    invoice_id: str,
    reason: str = "",
    db: Session = Depends(get_db)
):
    """יצירת חשבונית זיכוי"""
    require_durable_adapter()
    service = InvoiceService(db)
    return await service.create_credit_note(invoice_id, reason)


@router.post("/invoices/sync")
async def sync_invoices(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """סנכרון חשבוניות מ-SUMIT"""
    service = InvoiceService(db)
    
    from_dt = date.fromisoformat(from_date) if from_date else None
    to_dt = date.fromisoformat(to_date) if to_date else None
    
    return await service.sync_invoices_from_sumit(from_dt, to_dt)


@router.get("/invoices/summary")
async def get_invoice_summary(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """סיכום חשבוניות"""
    service = InvoiceService(db)
    
    from_dt = date.fromisoformat(from_date) if from_date else None
    to_dt = date.fromisoformat(to_date) if to_date else None
    
    return await service.get_invoice_summary(from_dt, to_dt)


@router.post("/invoices/reminders")
async def send_reminders(
    days_overdue: int = 7,
    db: Session = Depends(get_db)
):
    """שליחת תזכורות לחשבוניות באיחור"""
    service = InvoiceService(db)
    return await service.send_payment_reminders(days_overdue)


# ==================== Payment Request Endpoints ====================

@router.post("/payments/requests")
async def create_payment_request(
    request: PaymentRequestModel,
    db: Session = Depends(get_db)
):
    """יצירת בקשת תשלום"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    
    allowed = None
    if request.allowed_methods:
        allowed = [PaymentMethod(m) for m in request.allowed_methods]
    
    return await service.create_payment_request(
        customer_id=request.customer_id,
        customer_name=request.customer_name,
        customer_email=request.customer_email,
        amount=request.amount,
        description=request.description,
        customer_phone=request.customer_phone,
        invoice_id=request.invoice_id,
        allowed_methods=allowed,
        expires_in_days=request.expires_in_days,
        installments_allowed=request.installments_allowed,
        max_installments=request.max_installments
    )


@router.post("/payments/requests/{request_id}/send")
async def send_payment_request(
    request_id: str,
    send_email: bool = True,
    send_sms: bool = False,
    db: Session = Depends(get_db)
):
    """שליחת בקשת תשלום"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.send_payment_request(request_id, send_email, send_sms)


@router.post("/payments/requests/{request_id}/process")
async def process_payment(
    request_id: str,
    request: ProcessPaymentRequest,
    db: Session = Depends(get_db)
):
    """עיבוד תשלום"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.process_payment(
        request_id,
        PaymentMethod(request.payment_method),
        request.card_details,
        request.installments
    )


@router.get("/payments/requests")
async def list_payment_requests(
    customer_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """רשימת בקשות תשלום"""
    service = PaymentRequestService(db)
    status_enum = PaymentRequestStatus(status) if status else None
    return await service.list_payment_requests(customer_id, status_enum)


# ==================== Standing Order Endpoints ====================

@router.post("/payments/standing-orders")
async def create_standing_order(
    request: StandingOrderRequest,
    db: Session = Depends(get_db)
):
    """יצירת הוראת קבע"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    
    start = date.fromisoformat(request.start_date) if request.start_date else None
    end = date.fromisoformat(request.end_date) if request.end_date else None
    
    return await service.create_standing_order(
        customer_id=request.customer_id,
        customer_name=request.customer_name,
        amount=request.amount,
        frequency=RecurringFrequency(request.frequency),
        card_details=request.card_details,
        description=request.description,
        start_date=start,
        end_date=end
    )


@router.post("/payments/standing-orders/{order_id}/charge")
async def charge_standing_order(
    order_id: str,
    db: Session = Depends(get_db)
):
    """חיוב הוראת קבע"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.charge_standing_order(order_id)


@router.delete("/payments/standing-orders/{order_id}")
async def cancel_standing_order(
    order_id: str,
    reason: str = "",
    db: Session = Depends(get_db)
):
    """ביטול הוראת קבע"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.cancel_standing_order(order_id, reason)


@router.get("/payments/standing-orders")
async def list_standing_orders(
    customer_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """רשימת הוראות קבע"""
    service = PaymentRequestService(db)
    return await service.list_standing_orders(customer_id, status)


@router.post("/payments/standing-orders/run-scheduled")
async def run_scheduled_charges(
    db: Session = Depends(get_db)
):
    """הרצת חיובים מתוזמנים"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.run_scheduled_charges()


# ==================== Payment Demand Endpoints ====================

@router.post("/payments/demands")
async def create_payment_demand(
    request: PaymentDemandRequest,
    db: Session = Depends(get_db)
):
    """יצירת דרישת תשלום"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.create_payment_demand(
        customer_id=request.customer_id,
        customer_name=request.customer_name,
        amount=request.amount,
        due_date=date.fromisoformat(request.due_date),
        description=request.description,
        related_invoices=request.related_invoices,
        payment_methods=request.payment_methods
    )


@router.post("/payments/demands/{demand_id}/send")
async def send_payment_demand(
    demand_id: str,
    send_email: bool = True,
    send_sms: bool = False,
    db: Session = Depends(get_db)
):
    """שליחת דרישת תשלום"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.send_payment_demand(demand_id, send_email, send_sms)


@router.post("/payments/demands/{demand_id}/mark-paid")
async def mark_demand_paid(
    demand_id: str,
    payment_method: str,
    payment_reference: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """סימון דרישה כשולמה"""
    require_durable_adapter()
    service = PaymentRequestService(db)
    return await service.mark_demand_paid(
        demand_id,
        PaymentMethod(payment_method),
        payment_reference
    )


@router.get("/payments/demands")
async def list_payment_demands(
    customer_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """רשימת דרישות תשלום"""
    service = PaymentRequestService(db)
    return await service.list_payment_demands(customer_id, status)


# ==================== Agreement Endpoints ====================

@router.post("/agreements")
async def create_agreement(
    request: AgreementRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """יצירת הסכם"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    
    return await service.create_agreement(
        customer_id=request.customer_id,
        customer_name=request.customer_name,
        agreement_type=AgreementType(request.agreement_type),
        title=request.title,
        total_value=request.total_value,
        billing_cycle=BillingCycle(request.billing_cycle),
        start_date=date.fromisoformat(request.start_date),
        end_date=date.fromisoformat(request.end_date) if request.end_date else None,
        description=request.description,
        auto_renew=request.auto_renew,
        payment_terms_days=request.payment_terms_days,
        milestones=request.milestones
    )


@router.put("/agreements/{agreement_id}")
async def update_agreement(
    agreement_id: str,
    updates: AgreementUpdateRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """עדכון הסכם"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    try:
        return await service.update_agreement(agreement_id, **updates.model_dump(exclude_unset=True))
    except AgreementNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.delete("/agreements/{agreement_id}")
async def cancel_agreement(
    agreement_id: str,
    reason: str = "",
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """ביטול הסכם"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    try:
        return await service.cancel_agreement(agreement_id, reason)
    except AgreementNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/agreements")
async def list_agreements(
    customer_id: Optional[str] = None,
    agreement_type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """רשימת הסכמים"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    
    type_enum = AgreementType(agreement_type) if agreement_type else None
    status_enum = AgreementStatus(status) if status else None
    
    return await service.list_agreements(customer_id, type_enum, status_enum)


@router.get("/agreements/revenue-summary")
async def get_agreement_revenue_summary(
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """סיכום הכנסות מהסכמים"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    return await service.get_agreement_revenue_summary()


# ==================== Cash Flow Endpoints ====================

@router.post("/cashflow/sync-invoices")
async def sync_outstanding_invoices(
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
    _actor=Depends(require_admin),
):
    """סנכרון חשבוניות פתוחות"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    try:
        return await service.sync_outstanding_invoices()
    except ProviderAccessDisabledError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except SumitRequestBudgetError as exc:
        raise HTTPException(status_code=429, detail=str(exc))
    except InvoiceSyncError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/cashflow/expenses")
async def add_expected_expense(
    request: CashFlowEntryRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """הוספת הוצאה צפויה"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    return await service.add_expected_expense(
        amount=request.amount,
        date=date.fromisoformat(request.date),
        category=request.category,
        description=request.description,
        probability=request.probability
    )


@router.post("/cashflow/transactions")
async def record_transaction(
    request: CashFlowEntryRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """רישום עסקה בפועל"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    return await service.record_actual_transaction(
        amount=request.amount,
        date=date.fromisoformat(request.date),
        flow_type=CashFlowType(request.flow_type),
        category=request.category,
        description=request.description
    )


@router.get("/cashflow/projection")
async def get_cash_flow_projection(
    start_date: Optional[str] = None,
    periods: int = 12,
    opening_balance: float = 0.0,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """תחזית תזרים מזומנים"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    
    start = date.fromisoformat(start_date) if start_date else date.today()
    
    return await service.get_cash_flow_projection(start, periods, opening_balance)


@router.get("/cashflow/summary")
async def get_cash_flow_summary(
    start_date: Optional[str] = None,
    periods: int = 12,
    opening_balance: float = 0.0,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """סיכום תזרים מזומנים"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    
    start = date.fromisoformat(start_date) if start_date else date.today()
    
    return await service.get_cash_flow_summary(start, periods, opening_balance)


@router.post("/cashflow/forecast")
async def forecast_cash_flow(
    request: ForecastRequest,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """חיזוי תזרים מזומנים"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    return await service.forecast_cash_flow(
        historical_months=request.historical_months,
        forecast_months=request.forecast_months,
        method=request.method
    )


@router.get("/cashflow/payment-patterns")
async def analyze_payment_patterns(
    customer_id: Optional[str] = None,
    db: Session = Depends(get_db),
    org_id: int = Depends(get_current_org_id),
):
    """ניתוח דפוסי תשלום"""
    service = AgreementCashFlowService(db, organization_id=org_id)
    return await service.analyze_payment_patterns(customer_id)
