from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Brand(db.Model):
    __tablename__ = "T_BRAND_LIST"
    bl_id = db.Column("BL_ID", db.Integer, primary_key=True)
    brand_name = db.Column("BRAND_NAME", db.String(200))


class Category(db.Model):
    __tablename__ = "T_PRODUCT_CATEGORY"
    pc_id = db.Column("PC_ID", db.Integer, primary_key=True)
    cat_name = db.Column("CAT_NAME", db.String(4000))
    description = db.Column("DESCRIPTION", db.String(4000))


class BrandCategoryMap(db.Model):
    __tablename__ = "T_BRAND_PROD_CATG_MAP"
    bpcm_id = db.Column("BPCM_ID", db.Integer, primary_key=True)
    brand_id = db.Column("BRAND_ID", db.Integer, db.ForeignKey("T_BRAND_LIST.BL_ID"))
    prod_catg_id = db.Column("PROD_CATG_ID", db.Integer, db.ForeignKey("T_PRODUCT_CATEGORY.PC_ID"))

    brand = db.relationship("Brand")
    category = db.relationship("Category")

    @property
    def label(self):
        brand = self.brand.brand_name if self.brand else "?"
        cat = self.category.cat_name if self.category else "?"
        return f"{brand} — {cat}"


class Supplier(db.Model):
    __tablename__ = "T_SUPPLIER"
    supplier_id = db.Column("SUPPLIER_ID", db.Integer, primary_key=True)
    supplier_name = db.Column("SUPPLIER_NAME", db.String(100), nullable=False)
    supplier_type = db.Column("SUPPLIER_TYPE", db.String(50))
    contact_person = db.Column("CONTACT_PERSON", db.String(100))
    phone_no = db.Column("PHONE_NO", db.Integer)
    email = db.Column("EMAIL", db.String(100))
    address = db.Column("ADDRESS", db.String(300))
    city = db.Column("CITY", db.String(50))
    state = db.Column("STATE", db.String(50))
    pin_code = db.Column("PIN_CODE", db.Integer)
    gst_no = db.Column("GST_NO", db.String(15))
    payment_terms = db.Column("PAYMENT_TERMS", db.String(100))
    is_active = db.Column("IS_ACTIVE", db.String(1), default="Y")


class Customer(db.Model):
    __tablename__ = "T_CUSTOMER"
    cust_id = db.Column("CUST_ID", db.Integer, primary_key=True)
    cust_name = db.Column("CUST_NAME", db.String(100), nullable=False)
    phone_no = db.Column("PHONE_NO", db.Integer)
    email = db.Column("EMAIL", db.String(100))
    address = db.Column("ADDRESS", db.String(300))
    city = db.Column("CITY", db.String(50))
    state = db.Column("STATE", db.String(50))
    gst_no = db.Column("GST_NO", db.String(15))
    is_active = db.Column("IS_ACTIVE", db.String(1), default="Y")


class Product(db.Model):
    __tablename__ = "T_PRODUCT"
    prod_id = db.Column("PROD_ID", db.Integer, primary_key=True)
    prod_name = db.Column("PROD_NAME", db.String(100), nullable=False)
    bpcm_id = db.Column("BPCM_ID", db.Integer, db.ForeignKey("T_BRAND_PROD_CATG_MAP.BPCM_ID"), nullable=False)
    description = db.Column("DESCRIPTION", db.String(500))
    sku = db.Column("SKU", db.String(50))
    cost_price = db.Column("COST_PRICE", db.Numeric)
    selling_price = db.Column("SELLING_PRICE", db.Numeric, nullable=False)
    hsqc_code = db.Column("HSQC_CODE", db.String(20))
    unit_of_measure = db.Column("UNIT_OF_MEASURE", db.String(20), default="Pcs")
    reorder_level = db.Column("REORDER_LEVEL", db.Integer, default=10)
    reorder_quantity = db.Column("REORDER_QUANTITY", db.Integer, default=25)
    is_active = db.Column("IS_ACTIVE", db.String(1), default="Y")
    gst_rate = db.Column("GST_RATE", db.Numeric)

    brand_category = db.relationship("BrandCategoryMap")


class PurchaseOrder(db.Model):
    __tablename__ = "T_PURCHASE_ORDER"
    po_id = db.Column("PO_ID", db.Integer, primary_key=True)
    po_no = db.Column("PO_NO", db.Integer)
    supplier_id = db.Column("SUPPLIER_ID", db.Integer, db.ForeignKey("T_SUPPLIER.SUPPLIER_ID"), nullable=False)
    po_date = db.Column("PO_DATE", db.Date)
    expected_delivery_date = db.Column("EXPECTED_DELIVERY_DATE", db.Date)
    actual_delivery_date = db.Column("ACTUAL_DELIVERY_DATE", db.Date)
    total_amt = db.Column("TOTAL_AMT", db.Numeric)
    po_status = db.Column("PO_STATUS", db.String(20), default="Draft")
    notes = db.Column("NOTES", db.String(500))

    supplier = db.relationship("Supplier")
    items = db.relationship(
        "PurchaseOrderItem", backref="purchase_order",
        order_by="PurchaseOrderItem.po_item_id", cascade="all, delete-orphan",
    )


class PurchaseOrderItem(db.Model):
    __tablename__ = "T_PURCHASE_ORDER_ITEM"
    po_item_id = db.Column("PO_ITEM_ID", db.Integer, primary_key=True)
    po_id = db.Column("PO_ID", db.Integer, db.ForeignKey("T_PURCHASE_ORDER.PO_ID"), nullable=False)
    prod_id = db.Column("PROD_ID", db.Integer, db.ForeignKey("T_PRODUCT.PROD_ID"), nullable=False)
    order_quantity = db.Column("ORDER_QUANTITY", db.Integer, nullable=False)
    unit_price = db.Column("UNIT_PRICE", db.Numeric, nullable=False)
    item_total = db.Column("ITEM_TOTAL", db.Numeric)
    received_quantity = db.Column("RECEIVED_QUANTITY", db.Integer, default=0)

    product = db.relationship("Product")


class StockLedger(db.Model):
    __tablename__ = "T_STOCK_LEDGER"
    ledger_id = db.Column("LEDGER_ID", db.Integer, primary_key=True)
    prod_id = db.Column("PROD_ID", db.Integer, db.ForeignKey("T_PRODUCT.PROD_ID"), nullable=False)
    transaction_type = db.Column("TRANSACTION_TYPE", db.String(20), nullable=False)
    reference_id = db.Column("REFERENCE_ID", db.String(50))
    in_quantity = db.Column("IN_QUANTITY", db.Integer, default=0)
    out_quantity = db.Column("OUT_QUANTITY", db.Integer, default=0)
    balance_after = db.Column("BALANCE_AFTER", db.Integer)
    transaction_date = db.Column("TRANSACTION_DATE", db.Date)
    notes = db.Column("NOTES", db.String(500))

    product = db.relationship("Product")


class StockAdjustment(db.Model):
    __tablename__ = "T_STOCK_ADJUSTMENT"
    adj_id = db.Column("ADJ_ID", db.Integer, primary_key=True)
    prod_id = db.Column("PROD_ID", db.Integer, db.ForeignKey("T_PRODUCT.PROD_ID"), nullable=False)
    adjustment_type = db.Column("ADJUSTMENT_TYPE", db.String(30), nullable=False)
    quantity_adjusted = db.Column("QUANTITY_ADJUSTED", db.Integer, nullable=False)
    reason = db.Column("REASON", db.String(300))
    adjustment_date = db.Column("ADJUSTMENT_DATE", db.Date)
    approved_by = db.Column("APPROVED_BY", db.String(50))
    approved_date = db.Column("APPROVED_DATE", db.Date)

    product = db.relationship("Product")


class Invoice(db.Model):
    __tablename__ = "T_INVOICE"
    inv_id = db.Column("INV_ID", db.Integer, primary_key=True)
    invoice_no = db.Column("INVOICE_NO", db.Integer)
    customer_name = db.Column("CUSTOMER_NAME", db.String(300))
    phone_no = db.Column("PHONE_NO", db.Integer)
    invoice_date = db.Column("INVOICE_DATE", db.Date)
    invoice_typ = db.Column("INVOICE_TYP", db.String(100))
    payment_typ = db.Column("PAYMENT_TYP", db.String(100))
    payment_status = db.Column("PAYMENT_STATUS", db.String(10))
    invoice_amt = db.Column("INVOICE_AMT", db.Numeric)
    amt_paid = db.Column("AMT_PAID", db.Numeric)
    amt_balance = db.Column("AMT_BALANCE", db.Numeric)
    cust_id = db.Column("CUST_ID", db.Integer, db.ForeignKey("T_CUSTOMER.CUST_ID"))
    taxable_amt = db.Column("TAXABLE_AMT", db.Numeric)
    cgst_amt = db.Column("CGST_AMT", db.Numeric)
    sgst_amt = db.Column("SGST_AMT", db.Numeric)
    igst_amt = db.Column("IGST_AMT", db.Numeric)

    customer = db.relationship("Customer")
    items = db.relationship(
        "InvoiceProduct", backref="invoice",
        order_by="InvoiceProduct.inv_product_id", cascade="all, delete-orphan",
    )


class InvoiceProduct(db.Model):
    __tablename__ = "T_INVOICE_PRODUCT"
    inv_product_id = db.Column("INV_PRODUCT_ID", db.Integer, primary_key=True)
    ip_inv_id = db.Column("IP_INV_ID", db.Integer, db.ForeignKey("T_INVOICE.INV_ID"))
    inv_prod_quantity = db.Column("INV_PROD_QUANTITY", db.Integer)
    rate = db.Column("RATE", db.Numeric)
    price = db.Column("PRICE", db.Numeric)
    prod_id = db.Column("PROD_ID", db.Integer, db.ForeignKey("T_PRODUCT.PROD_ID"))
    taxable_value = db.Column("TAXABLE_VALUE", db.Numeric)
    cgst_amt = db.Column("CGST_AMT", db.Numeric)
    sgst_amt = db.Column("SGST_AMT", db.Numeric)
    igst_amt = db.Column("IGST_AMT", db.Numeric)

    product = db.relationship("Product")
