# EDI Transformer

> **The problem:** Freight carriers report shipment locations and delivery status using EDI — a 40-year-old messaging format that looks like gibberish to modern systems. Supply chain visibility platforms like project44 need that data in clean, structured JSON. This tool does that conversion.

Built to demonstrate core Technical Integration Manager skills: parsing legacy carrier data formats, transforming them to modern standards, and making shipment visibility data usable.

---

## What it does

A carrier sends this — a raw **EDI 214 Shipment Status Update**:

```
ISA*00*          *00*          *ZZ*CARRIER123     *ZZ*SHIPPER456     *230601*1200*^*00401*000000001*0*P*:~
GS*QM*CARRIER123*SHIPPER456*20230601*1200*1*X*004010~
ST*214*0001~
BSX*PRO-789456*M**FTL*CRTR~
AT7*X3*NS***20230603*1430*ET~
MS1*Indianapolis*IN*US~
L11*BOL123456*BM*Bill of Lading~
N1*SH*Acme Corp*ZZ*ACME001~
N3*100 Industrial Blvd~
N4*Chicago*IL*60601*US~
```

This tool transforms it into clean, labeled JSON:

```json
{
  "transaction_type": "214",
  "shipment": {
    "pro_number": "PRO-789456",
    "scac": "CRTR",
    "bill_of_lading": "BOL123456"
  },
  "status": {
    "code": "X3",
    "label": "Delivered",
    "date": "2023-06-03",
    "time": "14:30"
  },
  "location": {
    "city": "Indianapolis",
    "state": "IN",
    "country": "US"
  },
  "parties": [
    {
      "role_label": "Shipper",
      "name": "Acme Corp",
      "city": "Chicago",
      "state": "IL"
    }
  ]
}
```

That JSON is what a visibility platform can actually consume — to update a shipment tracker, trigger an alert, or feed a customer dashboard.

---

## Why this matters in supply chain

Most freight carriers — especially in truckload and LTL — still send shipment updates as EDI. When a carrier integrates with a platform like project44, someone has to:

1. Receive the raw EDI file
2. Parse and validate it
3. Map the carrier's fields to the platform's data model
4. Handle edge cases (missing fields, wrong codes, malformed segments)
5. Make the data available in real time

This tool covers steps 1–4. It's the kind of work that happens at the core of every carrier onboarding.

---

## Supported transaction types

| EDI Type | Name | What it represents |
|----------|------|--------------------|
| 204 | Load Tender | Shipper offers a shipment to a carrier |
| 214 | Shipment Status Update | Carrier reports location or delivery status |
| 990 | Response to Load Tender | Carrier accepts or rejects the load |

The **214** is the most critical for visibility — it's how carriers say "your freight is in Indianapolis" or "your shipment was delivered at 2:30pm."

---

## Installation

```bash
git clone https://github.com/goweraa/edi-transformer.git
cd edi-transformer
pip install -e .
```

---

## Usage

### CLI

```bash
# Parse and print JSON
edi-transformer samples/sample_214.edi --pretty

# Validate without full output
edi-transformer samples/sample_204.edi --validate

# Save to file
edi-transformer samples/sample_214.edi -o output.json

# Override detected transaction type
edi-transformer samples/sample.edi -t 214
```

### Desktop GUI

```bash
PYTHONPATH=. python3 gui.py
```

---

## Project structure

```
edi-transformer/
├── edi_transformer/       # Core library
│   ├── cli.py             # Command-line interface
│   ├── parser.py          # EDI parsing logic
│   ├── detector.py        # Auto-detect transaction type
│   ├── constants.py       # EDI codes and field mappings
│   └── handlers/          # Per-transaction-type handlers (204, 214, 990)
├── gui.py                 # Desktop GUI
├── samples/               # Sample EDI files
└── tests/                 # Unit tests
```
