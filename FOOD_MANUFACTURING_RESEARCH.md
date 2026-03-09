# Odoo for Food Manufacturing: BatchMaster Migration Research

## 1. Odoo's Built-in MRP Module

### What It Covers Out of the Box

**Bills of Materials / Formulas:**
- Multi-level BOMs with nested sub-assemblies
- BOM types: standard manufacturing BOM and Kit BOM
- Configurable BOM components with quantities, units of measure
- BOM-level `Quantity Formula` field for dynamic component quantity computation
- UoM conversions automatic within same category (kg to g, L to mL) -- cross-category (weight to volume) NOT supported natively
- BOM versioning via PLM module (Enterprise only)

**Production / Manufacturing Orders:**
- Manufacturing orders generated manually, from sales orders, or via reordering rules
- Work orders tied to work centers with operation routing
- Tablet/shop floor interface for operators (Enterprise only)
- Automatic scheduling based on machine availability, labor, material constraints (Enterprise)
- Master Production Schedule (MPS) for demand-based planning (Enterprise only)

**Lot Tracking:**
- Full lot and serial number tracking on raw materials and finished goods
- Upstream and downstream traceability reports
- Lot assignment at receipt, during manufacturing, and at shipment

**Expiration Dates:**
- Four configurable date fields per product: Expiration Date, Best Before Date, Removal Date, End of Life Date
- Each calculated as an offset (in days) from the receipt date
- Automated FEFO (First Expired, First Out) removal strategy

**Co-Products and By-Products:**
- Enable under Manufacturing > Configuration > Settings > Operations
- Each BOM can list additional products in a "By-products" tab
- By-product inventory updated automatically when MO is marked Done
- **Limitation:** True "co-products" (multiple primary outputs with cost allocation) require third-party apps

**Work Centers:**
- Hourly costs (labor + overhead)
- Capacity planning and scheduling
- OEE (Overall Equipment Effectiveness) tracking
- Maintenance integration (Enterprise)

**What It Does NOT Cover Natively:**
- Formula-based manufacturing with weight/volume scaling (partial -- UoM within category works, but no "scale recipe to batch size" beyond BOM quantity multiplication)
- Yield loss tracking / yield management per batch
- Process parameters (temperature, humidity, pH, mixing time) -- need custom fields or Quality worksheets
- HACCP plan management
- Allergen tracking
- Nutritional data management

---

## 2. Odoo's Built-in Quality Module (Enterprise Only)

### Quality Control Points (QCPs)
- Automatic quality checks triggered at specific operations (receipt, manufacturing, delivery)
- Scoped to specific products, product categories, or all products
- Control frequency: every time, randomly (percentage), or periodically

### Quality Check Types

| Check Type | Description |
|---|---|
| Pass/Fail | Binary pass or fail |
| Measure | Numeric measurement within a tolerance range |
| Take a Picture | Photo upload for visual inspection |
| Text | Free-text notes |
| Worksheet | Interactive form filled by operator |
| Register Production | Confirms quantity produced |

### Quality Alerts
- Create alerts when issues are found
- Assign to quality teams with root cause analysis
- Corrective/preventive action tracking
- Kanban workflow stages

### Limitations for Food
- No built-in HACCP plan structure
- No COA (Certificate of Analysis) generation
- No allergen-specific check types
- Process parameters must be captured via Measure checks or worksheets

---

## 3. Odoo Inventory Features for Food

### Lot Tracking
- Lot/serial tracking on all stock moves
- Upstream (raw material lots) and downstream (customer orders) traceability reports
- Lot-level notes and reference fields

### Expiration Date Management
- Four date types per product: Expiration, Best Before, Removal, End of Life
- Auto-calculated from receipt date + configured offset
- Alerts and filters for approaching expiration

### FEFO (First Expired, First Out)
- Set as removal strategy on warehouse locations
- Picks lots with nearest removal date first
- Per-location strategy (different zones can use different strategies)

### Other
- Putaway rules for routing to specific locations (cold storage, quarantine)
- Multi-warehouse support
- Barcode scanning (Enterprise)
- Replenishment rules with lead time calculations

---

## 4. Third-Party Apps to Fill the Gaps

### Allergen Tracking

| App | Publisher | Price | Versions | Notes |
|---|---|---|---|---|
| **Product Nutritional and Allergy Information** | OMAX Informatics | $59 | 12.0-19.0 | Allergen + nutritional tabs on product form, PDF reports |
| **Product Nutrition** | Cybrosys | Free (LGPL-3) | 16.0-18.0 | Nutrition, allergens, ingredients. Requires website_sale |
| **Product Allergens** | Nalios | $35 | 16.0-17.0 | EU 1169/2011 compliant. Shows allergens in production reports |

### Batch / Lot Costing

| App | Publisher | Price | Versions | Notes |
|---|---|---|---|---|
| **Manufacturing Product Lot Costing** | BROWSEINFO | $403 | 12.0-19.0 | Full cycle: purchase cost per lot through to finished goods. On-Premise only |
| **Process Costing in Manufacturing** | Probuse | $118 | 9.0-19.0 | Material/labor/overhead costing. Reporting only, no journal entries |

### Recipe / Formula Management

| App | Publisher | Price | Versions | Notes |
|---|---|---|---|---|
| **Recipe and Material Consumption** | Creative Dev | $69 | 17.0 | Basic recipe tracker for food businesses |
| **MRP BoM Line Formula for Quantity** | OCA | Free (AGPL-3) | 16.0-18.0 | Python formulas on BOM lines for dynamic scaling. Beta |

### Quality Control (Community Alternative)

| App | Publisher | Price | Versions | Notes |
|---|---|---|---|---|
| **Quality Control - Manufacturing** | Softhealer | $179 | 13.0-18.0 | 4 check types, mandatory QC, dashboards. Community-compatible |

### HACCP / Food Safety Compliance

**No standalone HACCP modules exist on the Odoo App Store.** Options:

1. **Odoo Foodsafe** by Accomodata (Belgium) -- Enterprise implementation template including lot management, traceability, QC, batch costing, SSCC labeling. Sold as consulting package. [accomodata.be/odoofoodsafe](https://www.accomodata.be/en_US/odoofoodsafe)

2. **Macrofix Food Safety Management** -- Custom implementation covering HACCP, ISO 22000, BRC, FSSC 22000. Includes digital HACCP plans, CCP identification, corrective action management. 4-12 week implementation. [macrofix.com](https://macrofix.com/odoo-software/food-safety-management-system/)

3. **DIY with Quality module** -- Configure quality control points as CCPs, Measure checks for critical limits, worksheets for monitoring logs, alerts for corrective actions.

### Food Labeling

No dedicated FDA nutrition label module. Approach:
- Use allergen/nutrition modules above to store data
- Use Odoo label printing or third-party label designer apps
- FDA compliance verification done independently

---

## 5. BatchMaster Data Mapping to Odoo

### What Lives in BatchMaster

| BatchMaster Concept | Odoo Equivalent | Gap |
|---|---|---|
| Formula/Recipe (versioned, with QC specs, SOPs) | `mrp.bom` + `mrp.bom.line` | Medium -- workable but less specialized |
| Batch Job / Electronic Batch Record (MBR) | `mrp.production` + `mrp.workorder` | High -- no 21 CFR Part 11 compliance |
| QC Test Definitions (embedded in formula) | `quality.point` (separate from BOM) | Medium -- requires configuration |
| QC Test Results per lot/batch | `quality.check` + `quality.alert` | Medium -- works but separated from formula |
| Certificate of Analysis (COA) | No native -- custom QWeb report | Medium -- buildable |
| Ingredient Specifications | `product.template` + custom fields | Medium -- needs third-party modules |
| Allergen Data (per-ingredient flags) | Third-party modules | Low -- good solutions exist |
| Lot Traceability + Recall | `stock.lot` + traceability reports | Low -- Odoo is strong here |
| Stability Testing | No equivalent | High -- needs custom development |
| Yield Management (expected vs actual, variance) | Partial (qty tracking only on MO) | High -- needs custom development |
| Process Parameters (temp, pH, moisture) | Custom fields or QC worksheets | Medium -- workable |
| Packaging Specifications | `product.packaging` (basic) | Medium -- less detailed |

### Migration Strategy

**Phase 1 -- Direct migration (standard Odoo models):**
- Products/Items -> `product.template` / `product.product`
- Customers/Vendors -> `res.partner`
- Formulas (basic) -> `mrp.bom` + `mrp.bom.line`
- By-products -> `mrp.bom.byproduct`
- Work Centers -> `mrp.workcenter`
- Operations/Routings -> `mrp.routing.workcenter`
- Lot Numbers -> `stock.lot` (with expiration dates)
- Inventory -> `stock.quant`

**Phase 2 -- Extended fields (third-party modules):**
- Allergen data -> OMAX or Cybrosys module
- Nutritional data -> same modules
- QC test specs -> `quality.point` configuration
- Certifications (Kosher, Halal, Organic) -> custom tags on products
- Batch/lot costing -> BROWSEINFO or Probuse module

**Phase 3 -- Custom development:**
- Historical batch records -> custom model or archived manufacturing orders
- Historical QC results -> import into `quality.check`
- COA templates -> custom QWeb report
- HACCP plans -> custom model or document management
- Process parameters per operation -> custom fields on `mrp.workorder`
- Yield variance tracking -> custom module

**Data that will NOT migrate cleanly:**
- BatchMaster formula version history (Odoo PLM uses different version model)
- 21 CFR Part 11 electronic signature audit trails
- Detailed per-batch costing breakdowns (need third-party module)
- Embedded QC specs within formulas (Odoo separates QC from BOMs)

---

## 6. Community vs Enterprise for Food Manufacturing

| Feature | Community | Enterprise |
|---|---|---|
| Basic MRP (BOMs, Manufacturing Orders) | Yes | Yes |
| Work Orders / Routing | Yes | Yes |
| By-Products | Yes | Yes |
| Lot/Serial Tracking | Yes | Yes |
| Expiration Dates / FEFO | Yes | Yes |
| **Quality Module** | **No** | **Yes** |
| **PLM (BOM Versioning)** | **No** | **Yes** |
| **Master Production Schedule** | **No** | **Yes** |
| **Barcode Scanning** | **No** | **Yes** |
| **Shop Floor / Tablet Interface** | **No** | **Yes** |
| **Maintenance Integration** | **No** | **Yes** |
| **Work Order Auto-Scheduling** | **No** | **Yes** |
| **Studio (no-code custom fields)** | **No** | **Yes** |

**Enterprise is effectively required for food manufacturing.** Quality module, PLM, barcode scanning, and shop floor interface are all critical.

### Pricing (2025-2026)

- **Enterprise Standard**: ~$31/user/month (all apps included)
- **Enterprise Custom**: ~$47/user/month (adds Studio, API, on-premise)
- **15-25 users estimate**: $5,600-$9,300/year in licensing
- **Third-party apps**: $500-$1,000 one-time
- **Custom sync/migration scripts**: Same approach as pfw-odoo-connector -- push BatchMaster data into Odoo MRP models via API

---

## 7. Summary: Gap Analysis

| Capability | BatchMaster | Odoo + Add-ons | Gap |
|---|---|---|---|
| Formula/recipe management | Native, deep | BOM + OCA formula module | **Medium** |
| Batch records (21 CFR Part 11) | Native | Manufacturing Orders | **High** |
| QC with embedded specs | Tight integration | Quality module (separate) | **Medium** |
| COA generation | Native, automatic | Custom report needed | **Medium** |
| Allergen tracking | Native per-ingredient | Third-party ($35-$60) | **Low** |
| Nutritional data | Native | Third-party (free-$60) | **Low** |
| Lot traceability | Native with recall | Native (solid) | **Low** |
| Expiration/shelf life | Native | Native (FEFO, 4 date types) | **Low** |
| Yield management | Native with variance | Partial (qty only) | **High** |
| Batch/lot costing | Native | Third-party ($118-$403) | **Medium** |
| HACCP compliance | Consultant packages | Implementation packages only | **High** |
| Process parameters | Native per operation | Custom fields or QC worksheets | **Medium** |
| Stability testing | Native | No equivalent | **High** |
| FDA compliance tools | Industry-specific | Not available | **High** |

**Bottom line:** Odoo can serve as a food manufacturing ERP but requires Enterprise edition, 3-5 third-party apps, and custom development. Strongest in inventory/lot tracking and expiration management. Weakest in batch record compliance, HACCP, yield variance, and stability testing. Engaging an Odoo partner with food manufacturing experience (Accomodata, Macrofix) is strongly recommended over DIY.
