# EDI Transformer

A command-line tool and desktop GUI for parsing raw EDI freight messages and converting them to clean, structured JSON.

Supports **EDI 204** (Load Tender), **EDI 214** (Shipment Status Update), and **EDI 990** (Response to Load Tender) — the three core transaction types used in freight and logistics.

Built as a portfolio project demonstrating supply chain data integration skills relevant to platforms like project44.

---

## Features

- Parse raw EDI files with automatic transaction type detection
- Output clean, labeled JSON (no EDI expertise required to read it)
- Validate segment structure and flag missing/malformed fields
- CLI for scripting and automation
- Desktop GUI (tkinter) for non-technical users

---

## Installation

```bash
git clone https://github.com/yourusername/edi-transformer.git
cd edi-transformer
pip install -e .
```

---

## Usage

### CLI

```bash
# Parse a file and print JSON to terminal
edi-transformer samples/sample_214.edi --pretty

# Validate without full output
edi-transformer samples/sample_204.edi --validate

# Save output to a file
edi-transformer samples/sample_214.edi -o output.json

# Override detected transaction type
edi-transformer samples/sample.edi -t 214
```

### Desktop GUI

```bash
PYTHONPATH=. python3 gui.py
```

---

## EDI Transaction Types

| Type | Name | Description |
|------|------|-------------|
| 204 | Load Tender | Shipper offers freight to a carrier |
| 214 | Shipment Status Update | Carrier reports location/status of freight |
| 990 | Response to Load Tender | Carrier accepts or rejects the load |

---

## Project Structure

```
edi-transformer/
├── edi_transformer/       # Core library
│   ├── cli.py             # Command-line interface
│   ├── parser.py          # EDI parsing logic
│   ├── detector.py        # Auto-detect transaction type
│   ├── constants.py       # EDI codes and mappings
│   └── handlers/          # Per-transaction-type handlers
├── gui.py                 # Desktop GUI (tkinter)
├── samples/               # Sample EDI files for testing
└── tests/                 # Unit tests
```

---

## Why EDI?

EDI (Electronic Data Interchange) is the messaging standard that has connected freight carriers, shippers, and brokers since the 1980s. Despite being old, it's deeply embedded in logistics infrastructure — most carriers still send shipment updates as EDI 214 messages. Tools that bridge legacy EDI and modern JSON-based platforms are essential in supply chain visibility.
