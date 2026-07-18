import os
from datetime import date, datetime

from dotenv import load_dotenv
from flask import Flask, Response, abort, flash, redirect, render_template, request, url_for
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from urllib.parse import quote_plus

from invoice_pdf import build_invoice_pdf
from models import (
    Brand, BrandCategoryMap, Category, Customer, Invoice, InvoiceProduct, Product,
    PurchaseOrder, PurchaseOrderItem, StockAdjustment, StockLedger, Supplier, db,
)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-local-tool")
app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"oracle+oracledb://{os.environ['ORACLE_USER']}:{quote_plus(os.environ['ORACLE_PASSWORD'])}"
    f"@{os.environ['ORACLE_HOST']}:{os.environ['ORACLE_PORT']}/?service_name={os.environ['ORACLE_SERVICE']}"
)
db.init_app(app)


def money(v):
    return f"{v:.2f}" if v is not None else ""


ENTITIES = {
    "brands": {
        "model": Brand,
        "pk": "bl_id",
        "label": "Brand",
        "label_plural": "Brands",
        "order_by": "brand_name",
        "search_fields": ["brand_name"],
        "fields": [
            {"name": "brand_name", "label": "Brand Name", "type": "text", "required": True},
        ],
        "list_columns": [("Brand Name", lambda r: r.brand_name)],
    },
    "categories": {
        "model": Category,
        "pk": "pc_id",
        "label": "Category",
        "label_plural": "Categories",
        "order_by": "cat_name",
        "search_fields": ["cat_name"],
        "fields": [
            {"name": "cat_name", "label": "Category Name", "type": "text", "required": True},
            {"name": "description", "label": "Description", "type": "text"},
        ],
        "list_columns": [
            ("Category Name", lambda r: r.cat_name),
            ("Description", lambda r: r.description or ""),
        ],
    },
    "brand-category-map": {
        "model": BrandCategoryMap,
        "pk": "bpcm_id",
        "label": "Brand ↔ Category Mapping",
        "label_plural": "Brand ↔ Category Mappings",
        "order_by": None,
        "search_fields": [],
        "fields": [
            {
                "name": "brand_id", "label": "Brand", "type": "select", "required": True,
                "choices": lambda: [(b.bl_id, b.brand_name) for b in Brand.query.order_by(Brand.brand_name)],
            },
            {
                "name": "prod_catg_id", "label": "Category", "type": "select", "required": True,
                "choices": lambda: [(c.pc_id, c.cat_name) for c in Category.query.order_by(Category.cat_name)],
            },
        ],
        "list_columns": [
            ("Brand", lambda r: r.brand.brand_name if r.brand else ""),
            ("Category", lambda r: r.category.cat_name if r.category else ""),
        ],
    },
    "suppliers": {
        "model": Supplier,
        "pk": "supplier_id",
        "label": "Supplier",
        "label_plural": "Suppliers",
        "order_by": "supplier_name",
        "search_fields": ["supplier_name", "city", "gst_no"],
        "wide": True,
        "fields": [
            {"name": "supplier_name", "label": "Supplier Name", "type": "text", "required": True},
            {"name": "supplier_type", "label": "Supplier Type", "type": "text"},
            {"name": "contact_person", "label": "Contact Person", "type": "text"},
            {"name": "phone_no", "label": "Phone No.", "type": "number"},
            {"name": "email", "label": "Email", "type": "text"},
            {"name": "gst_no", "label": "GST No.", "type": "text"},
            {"name": "address", "label": "Address", "type": "text", "full": True},
            {"name": "city", "label": "City", "type": "text"},
            {"name": "state", "label": "State", "type": "text"},
            {"name": "pin_code", "label": "PIN Code", "type": "number"},
            {"name": "payment_terms", "label": "Payment Terms", "type": "text"},
            {"name": "is_active", "label": "Active", "type": "checkbox"},
        ],
        "list_columns": [
            ("Supplier", lambda r: r.supplier_name),
            ("Type", lambda r: r.supplier_type or ""),
            ("City", lambda r: r.city or ""),
            ("Phone", lambda r: r.phone_no or ""),
            ("Active", lambda r: r.is_active),
        ],
    },
    "customers": {
        "model": Customer,
        "pk": "cust_id",
        "label": "Customer",
        "label_plural": "Customers",
        "order_by": "cust_name",
        "search_fields": ["cust_name", "city", "gst_no"],
        "wide": True,
        "fields": [
            {"name": "cust_name", "label": "Customer Name", "type": "text", "required": True},
            {"name": "phone_no", "label": "Phone No.", "type": "number"},
            {"name": "email", "label": "Email", "type": "text"},
            {"name": "gst_no", "label": "GST No.", "type": "text"},
            {"name": "address", "label": "Address", "type": "text", "full": True},
            {"name": "city", "label": "City", "type": "text"},
            {"name": "state", "label": "State", "type": "text"},
            {"name": "is_active", "label": "Active", "type": "checkbox"},
        ],
        "list_columns": [
            ("Customer", lambda r: r.cust_name),
            ("City", lambda r: r.city or ""),
            ("Phone", lambda r: r.phone_no or ""),
            ("Active", lambda r: r.is_active),
        ],
    },
    "products": {
        "model": Product,
        "pk": "prod_id",
        "label": "Product",
        "label_plural": "Products",
        "order_by": "prod_name",
        "search_fields": ["prod_name", "sku"],
        "wide": True,
        "fields": [
            {"name": "prod_name", "label": "Product Name", "type": "text", "required": True},
            {
                "name": "bpcm_id", "label": "Brand / Category", "type": "select", "required": True,
                "choices": lambda: [(m.bpcm_id, m.label) for m in BrandCategoryMap.query],
            },
            {"name": "sku", "label": "SKU", "type": "text"},
            {"name": "hsqc_code", "label": "HSN Code", "type": "text"},
            {"name": "unit_of_measure", "label": "Unit", "type": "text"},
            {"name": "cost_price", "label": "Cost Price", "type": "decimal"},
            {"name": "selling_price", "label": "Selling Price", "type": "decimal", "required": True},
            {"name": "gst_rate", "label": "GST Rate %", "type": "decimal"},
            {"name": "reorder_level", "label": "Reorder Level", "type": "number"},
            {"name": "reorder_quantity", "label": "Reorder Quantity", "type": "number"},
            {"name": "description", "label": "Description", "type": "text", "full": True},
            {"name": "is_active", "label": "Active", "type": "checkbox"},
        ],
        "list_columns": [
            ("Product", lambda r: r.prod_name),
            ("Brand / Category", lambda r: r.brand_category.label if r.brand_category else ""),
            ("SKU", lambda r: r.sku or ""),
            ("Cost", lambda r: money(r.cost_price)),
            ("Selling", lambda r: money(r.selling_price)),
            ("Active", lambda r: r.is_active),
        ],
    },
    "stock-adjustments": {
        "model": StockAdjustment,
        "pk": "adj_id",
        "label": "Stock Adjustment",
        "label_plural": "Stock Adjustments",
        "order_by": None,
        "search_fields": [],
        "fields": [
            {
                "name": "prod_id", "label": "Product", "type": "select", "required": True,
                "choices": lambda: [
                    (p.prod_id, f"{p.prod_name} ({p.sku or '—'})")
                    for p in Product.query.filter_by(is_active="Y").order_by(Product.prod_name)
                ],
            },
            {
                "name": "adjustment_type", "label": "Adjustment Type", "type": "select", "required": True,
                "choices": lambda: [("Increase", "Increase"), ("Decrease", "Decrease")],
            },
            {"name": "quantity_adjusted", "label": "Quantity", "type": "number", "required": True},
            {"name": "reason", "label": "Reason", "type": "text"},
        ],
        "list_columns": [
            ("Product", lambda r: r.product.prod_name if r.product else ""),
            ("Type", lambda r: r.adjustment_type),
            ("Quantity", lambda r: r.quantity_adjusted),
            ("Reason", lambda r: r.reason or ""),
            ("Date", lambda r: r.adjustment_date.strftime("%Y-%m-%d") if r.adjustment_date else ""),
        ],
        "on_create": lambda obj: setattr(obj, "adjustment_date", date.today()),
    },
}

NAV_ORDER = ["brands", "categories", "brand-category-map", "suppliers", "customers", "products", "stock-adjustments"]


def get_entity(entity_key):
    cfg = ENTITIES.get(entity_key)
    if cfg is None:
        abort(404)
    return cfg


def cast_value(raw, field_type):
    raw = (raw or "").strip()
    if field_type == "checkbox":
        return "Y" if raw else "N"
    if not raw:
        return None
    if field_type == "number":
        return int(raw)
    if field_type == "decimal":
        return float(raw)
    return raw


def apply_form(obj, cfg):
    for field in cfg["fields"]:
        if field["type"] == "checkbox":
            setattr(obj, field["name"], "Y" if request.form.get(field["name"]) else "N")
        else:
            setattr(obj, field["name"], cast_value(request.form.get(field["name"]), field["type"]))


@app.context_processor
def inject_nav():
    nav_items = [(url_for("list_view", entity_key=key), ENTITIES[key]["label_plural"]) for key in NAV_ORDER]
    nav_items.insert(6, (url_for("po_list_view"), "Purchase Orders"))
    nav_items.append((url_for("stock_ledger_view"), "Stock Ledger"))
    nav_items.append((url_for("invoice_list_view"), "Invoices"))
    return {"nav_items": nav_items}


@app.route("/")
def index():
    return redirect(url_for("list_view", entity_key="brands"))


@app.route("/<entity_key>/")
def list_view(entity_key):
    cfg = get_entity(entity_key)
    q = request.args.get("q", "").strip()
    query = cfg["model"].query
    if q and cfg["search_fields"]:
        conditions = [getattr(cfg["model"], f).ilike(f"%{q}%") for f in cfg["search_fields"]]
        query = query.filter(or_(*conditions))
    if cfg["order_by"]:
        query = query.order_by(getattr(cfg["model"], cfg["order_by"]))
    rows = query.all()
    return render_template("list.html", cfg=cfg, entity_key=entity_key, rows=rows, q=q)


@app.route("/<entity_key>/add", methods=["GET", "POST"])
def add_view(entity_key):
    cfg = get_entity(entity_key)
    if request.method == "POST":
        obj = cfg["model"]()
        apply_form(obj, cfg)
        if cfg.get("on_create"):
            cfg["on_create"](obj)
        db.session.add(obj)
        db.session.commit()
        return redirect(url_for("list_view", entity_key=entity_key))
    return render_template("form.html", cfg=cfg, entity_key=entity_key, obj=None)


@app.route("/<entity_key>/edit/<int:row_id>", methods=["GET", "POST"])
def edit_view(entity_key, row_id):
    cfg = get_entity(entity_key)
    obj = cfg["model"].query.get_or_404(row_id)
    if request.method == "POST":
        apply_form(obj, cfg)
        db.session.commit()
        return redirect(url_for("list_view", entity_key=entity_key))
    return render_template("form.html", cfg=cfg, entity_key=entity_key, obj=obj)


@app.route("/<entity_key>/delete/<int:row_id>", methods=["POST"])
def delete_view(entity_key, row_id):
    cfg = get_entity(entity_key)
    obj = cfg["model"].query.get_or_404(row_id)
    try:
        db.session.delete(obj)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash(f"Can't delete this {cfg['label'].lower()} — it's referenced elsewhere.")
    return redirect(url_for("list_view", entity_key=entity_key))


PO_STATUS_CHOICES = ["Draft", "Ordered", "Partially Received", "Received", "Cancelled"]


def parse_date_field(name):
    raw = request.form.get(name, "").strip()
    return datetime.strptime(raw, "%Y-%m-%d").date() if raw else None


def recompute_po_total(po):
    po.total_amt = sum((item.item_total or 0) for item in po.items)


@app.route("/purchase-orders/")
def po_list_view():
    q = request.args.get("q", "").strip()
    query = PurchaseOrder.query
    if q:
        query = query.join(Supplier).filter(
            or_(Supplier.supplier_name.ilike(f"%{q}%"), PurchaseOrder.po_status.ilike(f"%{q}%"))
        )
    orders = query.order_by(PurchaseOrder.po_id.desc()).all()
    return render_template("po_list.html", orders=orders, q=q)


@app.route("/purchase-orders/add", methods=["GET", "POST"])
def po_add_view():
    if request.method == "POST":
        po = PurchaseOrder(
            supplier_id=int(request.form["supplier_id"]),
            po_date=parse_date_field("po_date") or date.today(),
            expected_delivery_date=parse_date_field("expected_delivery_date"),
            po_status=request.form.get("po_status") or "Draft",
            notes=request.form.get("notes") or None,
        )
        db.session.add(po)
        db.session.commit()
        return redirect(url_for("po_items_view", po_id=po.po_id))
    suppliers = Supplier.query.filter_by(is_active="Y").order_by(Supplier.supplier_name).all()
    return render_template("po_form.html", po=None, suppliers=suppliers, status_choices=PO_STATUS_CHOICES, today=date.today().isoformat())


@app.route("/purchase-orders/edit/<int:po_id>", methods=["GET", "POST"])
def po_edit_view(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    if request.method == "POST":
        po.supplier_id = int(request.form["supplier_id"])
        po.po_date = parse_date_field("po_date") or po.po_date
        po.expected_delivery_date = parse_date_field("expected_delivery_date")
        po.actual_delivery_date = parse_date_field("actual_delivery_date")
        po.po_status = request.form.get("po_status") or po.po_status
        po.notes = request.form.get("notes") or None
        db.session.commit()
        return redirect(url_for("po_items_view", po_id=po.po_id))
    suppliers = Supplier.query.filter_by(is_active="Y").order_by(Supplier.supplier_name).all()
    return render_template("po_form.html", po=po, suppliers=suppliers, status_choices=PO_STATUS_CHOICES, today=date.today().isoformat())


@app.route("/purchase-orders/delete/<int:po_id>", methods=["POST"])
def po_delete_view(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    try:
        db.session.delete(po)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Can't delete this purchase order — it's referenced elsewhere.")
    return redirect(url_for("po_list_view"))


@app.route("/purchase-orders/<int:po_id>/items")
def po_items_view(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    products = Product.query.filter_by(is_active="Y").order_by(Product.prod_name).all()
    return render_template("po_items.html", po=po, products=products)


@app.route("/purchase-orders/<int:po_id>/items/add", methods=["POST"])
def po_item_add_view(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    qty = int(request.form["order_quantity"])
    unit_price = float(request.form["unit_price"])
    item = PurchaseOrderItem(
        po_id=po.po_id,
        prod_id=int(request.form["prod_id"]),
        order_quantity=qty,
        unit_price=unit_price,
        item_total=qty * unit_price,
    )
    db.session.add(item)
    db.session.flush()
    recompute_po_total(po)
    db.session.commit()
    return redirect(url_for("po_items_view", po_id=po_id))


@app.route("/purchase-orders/<int:po_id>/items/delete/<int:item_id>", methods=["POST"])
def po_item_delete_view(po_id, item_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    item = PurchaseOrderItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.flush()
    recompute_po_total(po)
    db.session.commit()
    return redirect(url_for("po_items_view", po_id=po_id))


@app.route("/purchase-orders/<int:po_id>/items/<int:item_id>/receive", methods=["POST"])
def po_item_receive_view(po_id, item_id):
    item = PurchaseOrderItem.query.get_or_404(item_id)
    item.received_quantity = item.order_quantity
    db.session.commit()
    return redirect(url_for("po_items_view", po_id=po_id))


@app.route("/stock-ledger/")
def stock_ledger_view():
    prod_id = request.args.get("prod_id", "").strip()
    query = StockLedger.query
    if prod_id:
        query = query.filter(StockLedger.prod_id == int(prod_id))
    entries = query.order_by(StockLedger.ledger_id.desc()).all()
    products = Product.query.order_by(Product.prod_name).all()
    return render_template("stock_ledger.html", entries=entries, products=products, selected_prod_id=prod_id)


INVOICE_TYPE_CHOICES = [("TAX_INVOICE", "Tax Invoice"), ("BILL_OF_SUPPLY", "Bill of Supply")]
PAYMENT_STATUS_CHOICES = ["Un-Paid", "Paid"]


def recompute_invoice_totals(invoice):
    invoice.invoice_amt = (invoice.taxable_amt or 0) + (invoice.cgst_amt or 0) + (invoice.sgst_amt or 0) + (invoice.igst_amt or 0)
    invoice.amt_balance = invoice.invoice_amt - (invoice.amt_paid or 0)


@app.route("/invoices/")
def invoice_list_view():
    q = request.args.get("q", "").strip()
    query = Invoice.query
    if q:
        query = query.filter(Invoice.customer_name.ilike(f"%{q}%"))
    invoices = query.order_by(Invoice.inv_id.desc()).all()
    return render_template("invoice_list.html", invoices=invoices, q=q)


@app.route("/invoices/add", methods=["GET", "POST"])
def invoice_add_view():
    if request.method == "POST":
        cust_id = request.form.get("cust_id") or None
        customer = Customer.query.get(int(cust_id)) if cust_id else None
        phone_no = request.form.get("phone_no", "").strip()
        invoice = Invoice(
            cust_id=int(cust_id) if cust_id else None,
            customer_name=request.form.get("customer_name", "").strip() or (customer.cust_name if customer else ""),
            phone_no=int(phone_no) if phone_no else (customer.phone_no if customer else None),
            invoice_date=parse_date_field("invoice_date") or date.today(),
            invoice_typ=request.form.get("invoice_typ") or "BILL_OF_SUPPLY",
            payment_typ=request.form.get("payment_typ") or None,
            payment_status=request.form.get("payment_status") or "Un-Paid",
            amt_paid=float(request.form.get("amt_paid") or 0),
            invoice_amt=0, amt_balance=0, taxable_amt=0, cgst_amt=0, sgst_amt=0, igst_amt=0,
        )
        db.session.add(invoice)
        db.session.commit()
        recompute_invoice_totals(invoice)
        db.session.commit()
        return redirect(url_for("invoice_items_view", inv_id=invoice.inv_id))
    customers = Customer.query.filter_by(is_active="Y").order_by(Customer.cust_name).all()
    return render_template(
        "invoice_form.html", invoice=None, customers=customers,
        type_choices=INVOICE_TYPE_CHOICES, status_choices=PAYMENT_STATUS_CHOICES, today=date.today().isoformat(),
    )


@app.route("/invoices/edit/<int:inv_id>", methods=["GET", "POST"])
def invoice_edit_view(inv_id):
    invoice = Invoice.query.get_or_404(inv_id)
    if request.method == "POST":
        cust_id = request.form.get("cust_id") or None
        invoice.cust_id = int(cust_id) if cust_id else None
        invoice.customer_name = request.form.get("customer_name", "").strip() or invoice.customer_name
        phone_no = request.form.get("phone_no", "").strip()
        invoice.phone_no = int(phone_no) if phone_no else invoice.phone_no
        invoice.invoice_date = parse_date_field("invoice_date") or invoice.invoice_date
        invoice.invoice_typ = request.form.get("invoice_typ") or invoice.invoice_typ
        invoice.payment_typ = request.form.get("payment_typ") or None
        invoice.payment_status = request.form.get("payment_status") or invoice.payment_status
        invoice.amt_paid = float(request.form.get("amt_paid") or 0)
        recompute_invoice_totals(invoice)
        db.session.commit()
        return redirect(url_for("invoice_items_view", inv_id=invoice.inv_id))
    customers = Customer.query.filter_by(is_active="Y").order_by(Customer.cust_name).all()
    return render_template(
        "invoice_form.html", invoice=invoice, customers=customers,
        type_choices=INVOICE_TYPE_CHOICES, status_choices=PAYMENT_STATUS_CHOICES, today=date.today().isoformat(),
    )


@app.route("/invoices/delete/<int:inv_id>", methods=["POST"])
def invoice_delete_view(inv_id):
    invoice = Invoice.query.get_or_404(inv_id)
    try:
        db.session.delete(invoice)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Can't delete this invoice — it's referenced elsewhere.")
    return redirect(url_for("invoice_list_view"))


@app.route("/invoices/<int:inv_id>/items")
def invoice_items_view(inv_id):
    invoice = Invoice.query.get_or_404(inv_id)
    products = Product.query.filter_by(is_active="Y").order_by(Product.prod_name).all()
    return render_template("invoice_items.html", invoice=invoice, products=products)


@app.route("/invoices/<int:inv_id>/items/add", methods=["POST"])
def invoice_item_add_view(inv_id):
    invoice = Invoice.query.get_or_404(inv_id)
    qty = int(request.form["inv_prod_quantity"])
    rate = float(request.form["rate"])
    item = InvoiceProduct(
        ip_inv_id=invoice.inv_id,
        prod_id=int(request.form["prod_id"]),
        inv_prod_quantity=qty,
        rate=rate,
        price=qty * rate,
    )
    db.session.add(item)
    db.session.commit()
    db.session.refresh(invoice)
    recompute_invoice_totals(invoice)
    db.session.commit()
    return redirect(url_for("invoice_items_view", inv_id=inv_id))


@app.route("/invoices/<int:inv_id>/items/delete/<int:item_id>", methods=["POST"])
def invoice_item_delete_view(inv_id, item_id):
    invoice = Invoice.query.get_or_404(inv_id)
    item = InvoiceProduct.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    recompute_invoice_totals(invoice)
    db.session.commit()
    return redirect(url_for("invoice_items_view", inv_id=inv_id))


@app.route("/invoices/<int:inv_id>/pdf")
def invoice_pdf_view(inv_id):
    invoice = Invoice.query.get_or_404(inv_id)
    buf = build_invoice_pdf(invoice)
    filename = f"invoice-{invoice.invoice_no}.pdf"
    return Response(
        buf.read(), mimetype="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


if __name__ == "__main__":
    app.run(debug=True, port=5001)
