# BatchMaster Database Schema Reference

Pervasive PSQL database, DSN=PFW_BFI, accessed via 32-bit Python (`C:\Python313-32\python.exe`) over ODBC.

**Total tables in PFW_BFI database**: 433

BatchMaster tables break into 5 categories: FM (Formula), PN (Production), BP (Batch Process), IN (Inventory/Specs), QC (Quality Control).

---

## Row Count Summary

| Table | Rows | Category | Description |
|-------|------|----------|-------------|
| **PNITEMH** | **617,871** | Production History | Historical batch ingredient lines |
| **PNBOMH** | **461,263** | Production History | Historical batch BOM lines |
| **PNFINGDH** | **81,857** | Production History | Historical finished goods |
| **FMREVHD** | **68,047** | Formula | Formula revision detail lines |
| **PNMASTH** | **60,010** | Production History | Historical batch master records |
| **FMITEM** | **7,768** | Formula | Formula ingredient lines |
| **FMREVHS** | **5,113** | Formula | Formula revision history summary |
| **PNBYPRDH** | **2,308** | Production History | Historical by-products |
| **INMSPEC** | **2,181** | Inventory Specs | Item manufacturing specifications |
| **PNITEM** | **1,381** | Production | Active batch ingredient lines |
| **INFSPEC** | **1,251** | Inventory Specs | Finished product specifications |
| **FMMAST** | **691** | Formula | Master formulas/recipes |
| **FMAPPRV** | **643** | Formula | Formula approvals |
| **PNBOM** | **564** | Production | Active batch BOM lines |
| **INCSPEC** | **470** | Inventory Specs | Container specifications |
| **PNFINGD** | **105** | Production | Active finished goods |
| **PNMAST** | **104** | Production | Active batch records |
| **FMMFGINS** | **53** | Formula | Manufacturing instructions |
| **FMREVBPD** | **13** | Formula | Formula revision by-product detail |
| **PNLOTH** | **6** | Production History | Historical lot tracking |
| **FMSTATD** | **6** | Formula | Formula status definitions |
| **FMCLASSD** | **5** | Formula | Formula class definitions |
| **FMBYPRD** | **2** | Formula | Formula by-products |
| **INQC** | **1** | Quality Control | Item QC test definitions |
| FMQC | 0 | Formula | Formula QC tests |
| FMQCD | 0 | Formula | Formula QC defaults |
| FMMACHIN | 0 | Formula | Machine centers |
| FMADDCST | 0 | Formula | Additional costs |
| FMCYCLE | 0 | Formula | Machine cycle times |
| FMOVERHD | 0 | Formula | Overhead definitions |
| PNLOT | 0 | Production | Active lot tracking |
| PNQCR | 0 | Production | Active QC results |
| PNBYPRD | 0 | Production | Active by-products |
| PNCRIT | 0 | Production | Critical items |
| PNQCRH | 0 | Production History | Historical QC results |
| PNSCHED | 0 | Production | Production schedule |
| PNRESPON | 0 | Production | Responsible persons |
| INQCD | 0 | Quality Control | QC test defaults |
| INQCR | 0 | Quality Control | QC test results |
| INMSPECL | 0 | Inventory Specs | Spec labels |

**Total across all BatchMaster tables with data: ~1,311,077 rows**

---

## Key Observations

1. **Active vs. History pattern**: Production tables follow a clear pattern where active data lives in `PN*` and completed/archived data moves to `PN*H` (History) tables. History tables are vastly larger (60K batches in history vs. 104 active).

2. **QC is largely unused**: FMQC, PNQCR, PNQCRH, INQCR, and INQCD are all empty (0 rows). Only INQC has 1 row. QC testing was not heavily used in BatchMaster at this facility.

3. **BP* tables are physically missing**: All Batch Process (BP*) table files are missing from disk (Btrieve Error 12). Table definitions exist in the data dictionary but the `.mkd` files are absent. Also `FMREC` is missing.

4. **INMSPEC has 255 spec value columns**: Heavily denormalized structure (Spec1val through Spec255val). The companion table INMSPECL (0 rows) was meant to label these columns but is empty.

5. **Formula revision history is deep**: 68,047 revision detail lines and 5,113 revision summaries across 691 formulas = ~7 revisions per formula on average.

6. **All data types are simple**: CHAR, DOUBLE, SMALLINT, INTEGER, DATE, TIME. No BLOBs, no complex types. ODBC extraction is straightforward.

7. **Key relationships**:
   - `FMMAST.Formkey` -> `FMITEM.Formkey` (formula to ingredients)
   - `PNMAST.Batchno` -> `PNITEM/PNBOM/PNFINGD.Batchno` (batch to details)
   - `PNMAST.Formkey` -> `FMMAST.Formkey` (batch to its formula)
   - `INFSPEC.Formkey` -> `FMMAST.Formkey` (finished product spec to formula)
   - `INMSPEC.Itemkey` -> PFW `INMAST.Itemkey` (item specs to item master)

---

## 1. Formula Tables (FM*)

### FMMAST -- Formula Master (691 rows)

Master recipe/formula records. Each row is a formula (recipe) for a product.

| Column | Type |
|--------|------|
| Formkey | CHAR |
| Desc1 | CHAR |
| Desc2 | CHAR |
| Formclasskey | CHAR |
| Formstat | CHAR |
| Notes | CHAR |
| Revdate | DATE |
| Revtime | TIME |
| Revreason | CHAR |
| Leadtime | SMALLINT |
| Lastmadedate | DATE |
| Lastmadetime | TIME |
| Outputformkey | CHAR |
| Msdstemplatekey | CHAR |
| Labeltemplatekey | CHAR |
| Markupfctr | DOUBLE |
| Lossfctr | DOUBLE |
| Lossconst | DOUBLE |
| Fixedcostlaborkey | CHAR |
| Fixedcostovrhdkey | CHAR |
| Fixedcostfctrhrs | DOUBLE |
| Varcost1maxwt | DOUBLE |
| Varcost1laborkey | CHAR |
| Varcost1ovrhdkey | CHAR |
| Varcost2maxwt | DOUBLE |
| Varcost2laborkey | CHAR |
| Varcost2ovrhdkey | CHAR |
| Varcost3maxwt | DOUBLE |
| Varcost3laborkey | CHAR |
| Varcost3ovrhdkey | CHAR |
| Specgravovrd | DOUBLE |
| Hmishealth | CHAR |
| Hmischronic | CHAR |
| Hmisflammability | CHAR |
| Hmisreactivity | CHAR |
| Hmispersprot | CHAR |
| Whmis | CHAR |
| Varcost4maxwt - Varcost10maxwt | DOUBLE |
| Varcost4laborkey - Varcost10laborkey | CHAR |
| Varcost4ovrhdkey - Varcost10ovrhdkey | CHAR |
| Machinecenterkey | CHAR |
| Setupcostlaborkey | CHAR |
| Setupcostovrhdkey | CHAR |
| Setupcosthours | DOUBLE |
| Misctext1 | CHAR |
| Misctext2 | CHAR |
| Miscnum1 | DOUBLE |
| Miscnum2 | DOUBLE |
| Miscdate | DATE |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Ppeoptions | CHAR |
| ApprovedFlag | CHAR |
| Userid | CHAR |
| Spare | CHAR |

### FMITEM -- Formula Ingredient Lines (7,768 rows)

Individual ingredient lines within formulas. Links to FMMAST via Formkey.

| Column | Type |
|--------|------|
| Formkey | CHAR |
| Seqno | SMALLINT |
| Linetyp | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Wtorunitqty | DOUBLE |
| Usewtvolalt | CHAR |
| Ovrhdkey | CHAR |
| Literaltext | CHAR |
| Loss | DOUBLE |
| Spare | CHAR |

### FMBYPRD -- Formula By-Products (2 rows)

By-products generated during formula production.

| Column | Type |
|--------|------|
| Formulakey | CHAR |
| Seqno | SMALLINT |
| Linetype | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Wtqty | DOUBLE |
| Usewtvolaltuom | CHAR |
| Ovrhdkey | CHAR |
| Literaltext | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### FMAPPRV -- Formula Approvals (643 rows)

Approval records for formulas.

| Column | Type |
|--------|------|
| Formulakey | CHAR |
| Approvedflag | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |

### FMREVHD -- Formula Revision Detail Lines (68,047 rows)

Historical revision detail lines for formula changes.

| Column | Type |
|--------|------|
| Formkey | CHAR |
| Revdate | DATE |
| Revtime | TIME |
| Seqno | SMALLINT |
| Linetyp | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Wtorunitqty | DOUBLE |
| Bywtvolaltuom | CHAR |
| Ovrhdkey | CHAR |
| Literaltext | CHAR |
| Loss | DOUBLE |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### FMREVHS -- Formula Revision History Summary (5,113 rows)

Summary-level history of formula revisions.

| Column | Type |
|--------|------|
| Formkey | CHAR |
| Revdate | DATE |
| Revtime | TIME |
| Revreason | CHAR |
| Userid | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### FMREVBPD -- Formula Revision By-Product Detail (13 rows)

Historical by-product revision details.

| Column | Type |
|--------|------|
| Formkey | CHAR |
| Revdate | DATE |
| Revtime | TIME |
| Seqno | SMALLINT |
| Linetyp | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Wtorunitqty | DOUBLE |
| Bywtvolaltuom | CHAR |
| Ovrhdkey | CHAR |
| Literaltext | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### FMCLASSD -- Formula Class Definitions (5 rows)

Formula classification categories.

| Column | Type |
|--------|------|
| Formclasskey | CHAR |
| Description | CHAR |
| Wipacct | CHAR |
| PctLossConstBatchWt | DOUBLE |
| PctFormulaLossFactor | DOUBLE |
| PctVarBatchWtOrderWt | DOUBLE |
| Spare | CHAR |

### FMSTATD -- Formula Status Definitions (6 rows)

Status code lookup table for formulas.

| Column | Type |
|--------|------|
| Formstat | CHAR |
| Description | CHAR |
| Spare | CHAR |

### FMMFGINS -- Manufacturing Instructions (53 rows)

Batch process text instructions.

| Column | Type |
|--------|------|
| Bpkey | CHAR |
| Seqno | SMALLINT |
| Bptext | CHAR |
| Spare | CHAR |

### FMQC -- Formula Quality Control Tests (0 rows)

| Column | Type |
|--------|------|
| Formkey | CHAR |
| Seqno | SMALLINT |
| Testdesc | CHAR |
| Testtyp | CHAR |
| Targetalphaval | CHAR |
| Numrangelow | DOUBLE |
| Numtargetval | DOUBLE |
| Numrangehigh | DOUBLE |
| Spare | CHAR |

### FMQCD -- Formula QC Test Defaults (0 rows)

| Column | Type |
|--------|------|
| Seqno | SMALLINT |
| Testdesc | CHAR |
| Testtyp | CHAR |
| Spare | CHAR |

### FMMACHIN -- Machine Centers (0 rows)

| Column | Type |
|--------|------|
| Machinecenterkey | CHAR |
| Description | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### FMADDCST -- Additional Costs (0 rows)

| Column | Type |
|--------|------|
| Laborcostkey | CHAR |
| Desc1 | CHAR |
| Desc2 | CHAR |
| Typlorx | CHAR |
| Costamt | DOUBLE |
| Ctrlacct | CHAR |
| Wipacct | CHAR |
| Varacct | CHAR |
| Offacct | CHAR |
| Spare | CHAR |

### FMCYCLE -- Machine Cycle Times (0 rows)

| Column | Type |
|--------|------|
| Machinecenterkey | CHAR |
| Itemkey | CHAR |
| Cycletimeminutes | DOUBLE |
| Cycleunit | CHAR |
| Capacity | DOUBLE |
| Capacityunit | CHAR |
| Setuphours | DOUBLE |
| Setupcostlaborkey | CHAR |
| Setupcostovrhdkey | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### FMOVERHD -- Overhead Cost Definitions (0 rows)

| Column | Type |
|--------|------|
| Ovrhdkey | CHAR |
| Description | CHAR |
| Typ | CHAR |
| Fctr | DOUBLE |
| Ctrlacct | CHAR |
| Wipacct | CHAR |
| Varacct | CHAR |
| Offacct | CHAR |
| Spare | CHAR |

### FM Tables Not Explored

- **FMMCHFRM** -- Machine/Formula cross-reference
- **FMONER0** through **FMONER3** -- Custom/user-defined fields
- **FMREC** -- ERROR: Btrieve Error 12 (file missing)

---

## 2. Production / Batch Tables (PN*)

### PNMAST -- Production/Batch Master (104 rows)

Active production batch records. Each row is a batch/production order.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Formkey | CHAR |
| Desc1 | CHAR |
| Desc2 | CHAR |
| Respkey | CHAR |
| Prodstat | CHAR |
| Ticketprinted | CHAR |
| Notes | CHAR |
| Dateentered | DATE |
| Timeentered | TIME |
| Startdate | DATE |
| Starttime | TIME |
| Compldate | DATE |
| Compltime | TIME |
| Custkey | CHAR |
| Fixedcostlaborkey | CHAR |
| Fixedcostovrhdkey | CHAR |
| Fixedcostfctr | DOUBLE |
| Varcost1maxwt - Varcost10maxwt | DOUBLE |
| Varcost1laborkey - Varcost10laborkey | CHAR |
| Varcost1ovrhdkey - Varcost10ovrhdkey | CHAR |
| Specgravovrd | DOUBLE |
| Masterstdwtrmc | DOUBLE |
| Masterspecgrav | DOUBLE |
| Fixedlaborcostamt | DOUBLE |
| Fixedovrhdtyp | CHAR |
| Fixedovrhdfctr | DOUBLE |
| Varlaborcostamt | DOUBLE |
| Varovrhdtyp | CHAR |
| Varovrhdfctr | DOUBLE |
| Sysdocid | INTEGER |
| Setupcostfctr | DOUBLE |
| Setupcostlaborkey | CHAR |
| Setupcostovrhdkey | CHAR |
| Batchtype | CHAR |
| Machinecenterkey | CHAR |
| Runhours | DOUBLE |
| Actualcompltime | TIME |
| Actualstartdate | DATE |
| Actualcompldate | DATE |
| Recuser | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Actualstarttime | TIME |
| Lastlineseqno | SMALLINT |
| Batchwipaccount | CHAR |
| Batchwipbalance | DOUBLE |
| Defaultlocation | CHAR |
| EditReportFlag | CHAR |
| Spare_1 | CHAR |

### PNMASTH -- Production/Batch History Master (60,010 rows)

Historical (completed/closed) batch records.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Formkey | CHAR |
| Desc1 | CHAR |
| Desc2 | CHAR |
| Respkey | CHAR |
| Notes | CHAR |
| Dateentered | DATE |
| Timeentered | TIME |
| Startdate | DATE |
| Starttime | TIME |
| Compldate | DATE |
| Compltime | TIME |
| Custkey | CHAR |
| Fixedcostfctr | DOUBLE |
| Fixedlaborcostkey | CHAR |
| Fixedlaborcostamt | DOUBLE |
| Fixedovrhdcostkey | CHAR |
| Fixedovrhdtyp | CHAR |
| Fixedovrhdfctr | DOUBLE |
| Varlaborcostkey | CHAR |
| Varlaborcostamt | DOUBLE |
| Varovrhdcostkey | CHAR |
| Varovrhdtyp | CHAR |
| Varovrhdfctr | DOUBLE |
| Actualbatchwtrmc | DOUBLE |
| Actualspecgrav | DOUBLE |
| Masterstdwtrmc | DOUBLE |
| Masterspecgrav | DOUBLE |
| Totalmatlwtused | DOUBLE |
| Totalmatlwtyield | DOUBLE |
| Processcell | CHAR |
| Setupcosthours | DOUBLE |
| Setuplaborkey | CHAR |
| Setuplaboramount | DOUBLE |
| Setupovrhdkey | CHAR |
| Setupovrhdtyp | CHAR |
| Setupovrhdfctr | DOUBLE |
| Totalmatlvolused | DOUBLE |
| Totalmatlvolyield | DOUBLE |
| Spare_1 | CHAR |
| Spare_2 | CHAR |
| Spare_3 | CHAR |

### PNITEM -- Batch Ingredient Lines (1,381 rows)

Active batch ingredient lines. Links to PNMAST via Batchno.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Seqno | SMALLINT |
| Linetyp | CHAR |
| Linestat | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Wtqtyreq | DOUBLE |
| Wtqtyused | DOUBLE |
| Usewtvolaltuom | CHAR |
| Ovrhdkey | CHAR |
| Literaltext | CHAR |
| Itemlaborcostreq | DOUBLE |
| Ovrhdcostreq | DOUBLE |
| Processreq | CHAR |
| Loss | DOUBLE |
| Recuser | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Lineseqno | SMALLINT |
| Spare | CHAR |

### PNITEMH -- Batch Ingredient Lines History (617,871 rows)

Historical ingredient lines from completed batches.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Seqno | SMALLINT |
| Linetyp | CHAR |
| Linestat | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Wtqtyreq | DOUBLE |
| Wtqtyused | DOUBLE |
| Usewtvolaltuom | CHAR |
| Ovrhdkey | CHAR |
| Literaltext | CHAR |
| Specgrav | DOUBLE |
| Actualitemlaborcost | DOUBLE |
| Actualovrhdcost | DOUBLE |
| Loss | DOUBLE |
| Spare | CHAR |

### PNBOM -- Batch BOM Lines (564 rows)

Active BOM lines for batches (packaging/container components).

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Linetyp | CHAR |
| Bomitemkey | CHAR |
| Bomlocation | CHAR |
| Bomqty | DOUBLE |
| Bomovrhdkey | CHAR |
| Itemlaborcostreq | DOUBLE |
| Ovrhdcostreq | DOUBLE |
| Seqno | SMALLINT |
| Qtyreq | DOUBLE |
| Qtyused | DOUBLE |
| Dfltqtyreq | DOUBLE |
| Dfltqtyused | DOUBLE |
| Qtytocommit | DOUBLE |
| Qtytoreq | DOUBLE |
| Resizeable | CHAR |
| Spare | CHAR |

### PNBOMH -- Batch BOM Lines History (461,263 rows)

Historical BOM lines from completed batches.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Linetyp | CHAR |
| Bomitemkey | CHAR |
| Bomlocation | CHAR |
| Bomqty | DOUBLE |
| Bomovrhdkey | CHAR |
| Actfgitemlaborcost | DOUBLE |
| Actfgovrhdcost | DOUBLE |
| Seqno | SMALLINT |
| Qtyreq | DOUBLE |
| Qtyused | DOUBLE |
| Spare | CHAR |

### PNFINGD -- Batch Finished Goods (105 rows)

Active finished goods produced from batches.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Seqno | SMALLINT |
| Itemstat | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Custkey | CHAR |
| Comment | CHAR |
| Qtyord | DOUBLE |
| Qtymade | DOUBLE |
| Contkey | CHAR |
| Contlocation | CHAR |
| Filllvl | DOUBLE |
| Filluom | CHAR |
| Specgrav | DOUBLE |
| Invuom | CHAR |
| Matlcost | DOUBLE |
| Contbomcost | DOUBLE |
| Laborcost | DOUBLE |
| Ovrhdcost | DOUBLE |
| Displayuom | CHAR |
| Lotno | CHAR |
| Quardate | DATE |
| Expdate | DATE |
| Ordno | CHAR |
| Excludefrommps | CHAR |
| Binno | CHAR |
| Sscc | CHAR |
| Labelprinted | CHAR |
| Spare | CHAR |

### PNFINGDH -- Batch Finished Goods History (81,857 rows)

Historical finished goods from completed batches.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Seqno | SMALLINT |
| Itemkey | CHAR |
| Location | CHAR |
| Contkey | CHAR |
| Contlocation | CHAR |
| Custkey | CHAR |
| Comment | CHAR |
| Qtyord | DOUBLE |
| Qtymade | DOUBLE |
| Filllvl | DOUBLE |
| Filluom | CHAR |
| Specgrav | DOUBLE |
| Invuom | CHAR |
| Actualmatlcost | DOUBLE |
| Actualcontbomcost | DOUBLE |
| Actuallaborcost | DOUBLE |
| Actualovrhdcost | DOUBLE |
| Displayuom | CHAR |
| Labelprinted | CHAR |
| Ordno | CHAR |
| Spare | CHAR |

### PNBYPRD -- Batch By-Products (0 rows)

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Seqno | SMALLINT |
| Itemkey | CHAR |
| Location | CHAR |
| Wtqtyordered | DOUBLE |
| Wtqtyproduced | DOUBLE |
| Usewtvolaltuom | CHAR |
| Ovrhdkey | CHAR |
| Totalcost | DOUBLE |
| Totalovrhdcost | DOUBLE |
| Processreq | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### PNBYPRDH -- Batch By-Products History (2,308 rows)

Historical by-products from completed batches.

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Seqno | SMALLINT |
| Itemkey | CHAR |
| Location | CHAR |
| Wtqtyordered | DOUBLE |
| Wtqtyproduced | DOUBLE |
| Usewtvolaltuom | CHAR |
| Ovrhdkey | CHAR |
| Totalcost | DOUBLE |
| Totalovrhdcost | DOUBLE |
| Processreq | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Spare | CHAR |

### PNLOT -- Batch Lot Tracking (0 rows)

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Rectyp | CHAR |
| Formkey | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Lotno | CHAR |
| Trndate | DATE |
| Trntime | TIME |
| Qty | DOUBLE |
| Custkey | CHAR |
| Apvendkey | CHAR |
| Appurchdate | DATE |
| Apdocno | CHAR |
| Appono | CHAR |
| Receivingno | CHAR |
| Lotbatchno | CHAR |
| Quardate | DATE |
| Expdate | DATE |
| Lotstat | CHAR |
| Qcteststat | CHAR |
| Qctestdate | DATE |
| Qctesttime | TIME |
| Lotstrengthfctr | DOUBLE |
| Origsysid | CHAR |
| Origdocid | INTEGER |
| Origlinsq | SMALLINT |
| Origlotsq | SMALLINT |
| Binno | CHAR |
| Sscc | CHAR |
| Batchlineseqno | SMALLINT |
| Spare | CHAR |

### PNLOTH -- Batch Lot Tracking History (6 rows)

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Rectyp | CHAR |
| Formkey | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Lotno | CHAR |
| Trndate | DATE |
| Trntime | TIME |
| Qty | DOUBLE |
| Custkey | CHAR |
| Apvendkey | CHAR |
| Appurchdate | DATE |
| Apdocno | CHAR |
| Appono | CHAR |
| Receivingno | CHAR |
| Lotbatchno | CHAR |
| Quardate | DATE |
| Expdate | DATE |
| Lotstat | CHAR |
| Qcteststat | CHAR |
| Qctestdate | DATE |
| Qctesttime | TIME |
| Lotstrengthfctr | DOUBLE |
| Origsysid | CHAR |
| Origdocid | INTEGER |
| Origlinsq | SMALLINT |
| Origlotsq | SMALLINT |
| Binno | CHAR |
| Sscc | CHAR |
| Spare | CHAR |

### PNQCR -- Batch QC Results (0 rows)

| Column | Type |
|--------|------|
| Batchno | CHAR |
| Seqno | SMALLINT |
| Formkey | CHAR |
| Testdesc | CHAR |
| Testtyp | CHAR |
| Targetalphaval | CHAR |
| Numrangelow | DOUBLE |
| Numtargetval | DOUBLE |
| Numrangehigh | DOUBLE |
| Resulttyp | CHAR |
| Resultalpha | CHAR |
| Resultnumeric | DOUBLE |
| Testdate | DATE |
| Testtime | TIME |
| Teststat | CHAR |
| Testedby | CHAR |
| Spare | CHAR |

### PNQCRH -- Batch QC Results History (0 rows)

Same schema as PNQCR.

### PNSCHED -- Production Schedule (0 rows)

| Column | Type |
|--------|------|
| Formkey | CHAR |
| Itemkey | CHAR |
| Location | CHAR |
| Qty | DOUBLE |
| Startdate | DATE |
| Starttime | TIME |
| Compldate | DATE |
| Compltime | TIME |
| Custkey | CHAR |
| Comment | CHAR |
| Recstat | CHAR |
| Ordno | CHAR |
| Prodlineid | CHAR |
| Filllineid | CHAR |
| Rectyp | CHAR |
| Excludefrommps | CHAR |
| Batchtype | CHAR |
| Machinecenterkey | CHAR |
| Batchsize | DOUBLE |
| Sizeunit | CHAR |
| Runhours | DOUBLE |
| Setuphours | DOUBLE |
| Createownbatch | CHAR |
| Batchno | CHAR |
| Setupcostlaborkey | CHAR |
| Setupcostovrhdkey | CHAR |
| Recuserid | CHAR |
| Recdate | DATE |
| Rectime | TIME |
| Lotnumber | CHAR |
| Spare | CHAR |

### PNRESPON -- Responsible Persons (0 rows)

| Column | Type |
|--------|------|
| Respkey | CHAR |
| Description | CHAR |
| Spare | CHAR |

### PNCRIT -- Critical Items (0 rows)

| Column | Type |
|--------|------|
| Itemkey | CHAR |
| Location | CHAR |
| Qtyreq | DOUBLE |
| Specgrav | DOUBLE |
| Wtvolaltuomflag | CHAR |
| Batchno | CHAR |
| Qtycommit | DOUBLE |
| Startdate | DATE |
| Altuomkey1 | CHAR |
| Altuomkey2 | CHAR |
| Altuomkey3 | CHAR |
| Wtvolbothflag | CHAR |

### PN Tables Not Explored

- **PNNEXTSY** -- Next system number/sequence
- **PNONER0** through **PNONER3** -- Custom/user-defined fields
- **PNSHFORM** -- Shop floor forms
- **PNTRANH** -- Transaction history

---

## 3. Batch Process Tables (BP*)

**ALL BP* tables returned Btrieve Error 12 -- physical files missing from disk.**

- BPMAST
- BPMASTD
- BPOVRD
- BPSFFCLS
- BPSFFORM
- BPSFHTYP
- BPSFMATL
- BPSFMCLS
- BPSFTMPL

---

## 4. Inventory / Spec Tables (IN* -- BatchMaster-specific)

### INMSPEC -- Item Manufacturing Specifications (2,181 rows)

Manufacturing specifications for raw materials. Contains 255 spec value fields (Spec1val through Spec255val) -- massive denormalized spec storage.

| Column | Type |
|--------|------|
| Itemkey | CHAR |
| Itemstat | CHAR |
| Notes1 - Notes4 | CHAR |
| Altuomkey1 - Altuomkey3 | CHAR |
| Wtvolorbothok | CHAR |
| Intermediatetyp | CHAR |
| Msdstemplatekey | CHAR |
| Labeltemplatekey | CHAR |
| Specgrav | DOUBLE |
| Spec1val through Spec255val | DOUBLE (255 columns) |
| Lotrelatedfields | CHAR |
| Shipconttyp | CHAR |
| Desc1 | CHAR |
| Retired | CHAR |
| Spare | CHAR |

### INMSPECL -- Item Spec Labels (0 rows)

Labels/descriptions for the 255 spec value columns in INMSPEC.

| Column | Type |
|--------|------|
| Seqno | SMALLINT |
| Description | CHAR |
| Datestamp | DATE |
| Rectimestamp | TIME |

### INFSPEC -- Finished Product Specifications (1,251 rows)

| Column | Type |
|--------|------|
| Itemkey | CHAR |
| Formkey | CHAR |
| Contkey | CHAR |
| Contlocation | CHAR |
| Itemstat | CHAR |
| Capacityqty | DOUBLE |
| Capacitywtorvol | CHAR |
| Qtyinlastcont | DOUBLE |
| Notes1 - Notes4 | CHAR |
| Soldby | CHAR |
| Upcacode | CHAR |
| Lotfieldsreqd | CHAR |
| Shipconttyp | CHAR |
| Desc1 | CHAR |
| Retired | CHAR |
| Spare | CHAR |

### INCSPEC -- Container Specifications (470 rows)

| Column | Type |
|--------|------|
| Itemkey | CHAR |
| Itemstat | CHAR |
| Notes1 - Notes4 | CHAR |
| Capacityqty | DOUBLE |
| Capacitywtorvol | CHAR |
| Lotfieldsreqd | CHAR |
| Shipconttyp | CHAR |
| Desc1 | CHAR |
| Spare | CHAR |

---

## 5. Quality Control Tables (QC/INQC)

### INQC -- Item QC Test Definitions (1 row)

| Column | Type |
|--------|------|
| Itemkey | CHAR |
| Seqno | SMALLINT |
| Testdesc | CHAR |
| Targettyp | CHAR |
| Targetalphaval | CHAR |
| Numrangelow | DOUBLE |
| Numtargetval | DOUBLE |
| Numrangehigh | DOUBLE |
| Spare | CHAR |

### INQCD -- Item QC Test Defaults (0 rows)

| Column | Type |
|--------|------|
| Seqno | SMALLINT |
| Testdesc | CHAR |
| Testtyp | CHAR |
| Spare | CHAR |

### INQCR -- Item QC Test Results (0 rows)

| Column | Type |
|--------|------|
| Lotno | CHAR |
| Seqno | SMALLINT |
| Itemkey | CHAR |
| Testdesc | CHAR |
| Testtyp | CHAR |
| Targetalphaval | CHAR |
| Numrangelow | DOUBLE |
| Numtargetval | DOUBLE |
| Numrangehigh | DOUBLE |
| Resulttyp | CHAR |
| Resultalpha | CHAR |
| Resultnumeric | DOUBLE |
| Testdate | DATE |
| Testtime | TIME |
| Teststat | CHAR |
| Testedby | CHAR |
| Spare | CHAR |
