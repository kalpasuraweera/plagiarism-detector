# Plagiarism Detection System

A **local**, **offline** plagiarism detection system for PDFs inspired by Turnitin-style pipelines, built entirely with open-source tools.

## Features

- **Dual Detection Pipeline**:
  - Classical fingerprinting (MinHash + Winnowing)
  - Semantic similarity (Sentence Transformers embeddings)
  - Hybrid scoring: `0.4 * MinHash + 0.6 * Embedding`

- **Fast Vector Search**: FAISS for cosine similarity indexing

- **Comprehensive Reports**: JSON + HTML with match details

- **Fully Offline**: No cloud APIs, no internet required

- **FastAPI Web Server**: Easy REST API integration

## Technology Stack

- **Python**: 3.11+
- **PDF Processing**: PyMuPDF (fitz)
- **NLP**: Sentence Transformers + spaCy
- **Vector Search**: FAISS (CPU)
- **Fingerprinting**: datasketch (MinHash/LSH)
- **Web API**: FastAPI + Uvicorn
- **Utilities**: NumPy, scikit-learn, RapidFuzz, Pydantic

## Project Structure

```
plagiarism_detector/
├── app/                          # FastAPI application
│   ├── main.py                   # FastAPI setup
│   └── api.py                    # REST endpoints
├── core/                         # Core logic
│   ├── pdf_extractor.py         # PDF text extraction & normalization
│   ├── chunker.py               # Sliding window text chunking
│   ├── fingerprint.py           # MinHash fingerprinting
│   ├── embeddings.py            # Sentence Transformers + FAISS
│   ├── similarity.py            # Hybrid scoring logic
│   ├── scoring.py               # Main orchestrator
│   └── report.py                # JSON & HTML report generation
├── models/
│   └── embedding_model.py       # Model wrapper
├── data/
│   ├── target/                  # Target PDFs to check
│   └── sources/                 # Source PDFs for comparison
├── reports/                     # Generated reports
├── config.py                    # Configuration constants
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## Installation

### 1. Prerequisites

- **Python 3.11+**
- **pip**
- ~4 GB disk space (for Sentence Transformers model)
- **CUDA** (optional, uses CPU by default)

### 2. Clone or Download

```bash
cd plagiarism_detector
```

### 3. Create Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Download Sentence Transformers Model

The model (`sentence-transformers/all-mpnet-base-v2`) will be automatically downloaded on first use.

**Or pre-download manually:**
```python
python -c "from sentence_transformers import SentenceTransformer; m = SentenceTransformer('sentence-transformers/all-mpnet-base-v2')"
```

## Configuration

Edit `config.py` to customize:

```python
# Text chunking
CHUNK_SIZE_TOKENS = 300
CHUNK_OVERLAP_TOKENS = 50

# Fingerprinting
SHINGLE_SIZE = 5
MINHASH_NUM_PERM = 128

# Embedding model
EMBEDDING_MODEL_NAME = "sentence-transformers/all-mpnet-base-v2"

# Scoring weights
MINHASH_WEIGHT = 0.4
EMBEDDING_WEIGHT = 0.6
SIMILARITY_THRESHOLD = 0.5

# FastAPI
API_HOST = "0.0.0.0"
API_PORT = 8000
```

## Usage

### Option A: FastAPI Web Server (Recommended)

**Easy Start with Scripts:**

**Windows:**
```bash
run.bat
```

**macOS/Linux:**
```bash
bash run.sh
```
Or make it executable first:
```bash
chmod +x run.sh
./run.sh
```

These scripts will:
1. Create virtual environment (if needed)
2. Install dependencies
3. Start the FastAPI server

**Manual Start:**
```bash
python app/main.py
```

Server runs at `http://localhost:8000`

**Interactive API docs:**
```
http://localhost:8000/docs
```

### Option B: Direct Python

**Create a script (e.g., `run_detection.py`):**

```python
from pathlib import Path
import logging
from core.scoring import PlagiarismScorer
from core.report import generate_reports

logging.basicConfig(level=logging.INFO)

# Initialize scorer
scorer = PlagiarismScorer(
    embedding_model_name="sentence-transformers/all-mpnet-base-v2",
    shingle_size=5,
    minhash_num_perm=128,
    chunk_size=300,
    chunk_overlap=50,
)

# Index source PDFs
sources_dir = Path("data/sources")
for pdf in sources_dir.glob("*.pdf"):
    print(f"Indexing {pdf.name}...")
    scorer.index_source(pdf)

# Check target PDF
target_pdf = Path("data/target/document.pdf")
print(f"\nChecking {target_pdf.name}...")
result = scorer.compute_plagiarism_score(target_pdf)

# Generate reports
json_file, html_file = generate_reports(
    result,
    Path("reports"),
    target_pdf.name,
)

print(f"\nResults:")
print(f"  Overall similarity: {result['overall_similarity_score']:.4f}")
print(f"  Plagiarism %: {result['overall_plagiarism_percentage']:.2f}%")
print(f"  Reports: {json_file}, {html_file}")
```

**Run:**
```bash
python run_detection.py
```

## API Endpoints

### POST `/api/initialize`
Initialize the plagiarism detector (loads models).

**Response:**
```json
{
  "status": "success",
  "message": "Plagiarism detector initialized successfully"
}
```

### POST `/api/upload-target`
Upload target PDF to check.

**Form Data:**
- `file`: PDF file

### POST `/api/upload-source`
Upload source PDF for comparison (auto-indexed).

**Form Data:**
- `file`: PDF file

### POST `/api/check`
Run plagiarism check on target against indexed sources.

**Body:**
```json
{
  "target_filename": "document.pdf",
  "similarity_threshold": 0.5
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "target_file": "document.pdf",
    "overall_similarity_score": 0.65,
    "overall_plagiarism_percentage": 32.5,
    "sources": [
      {
        "file": "source1.pdf",
        "similarity_score": 0.65,
        "plagiarism_percentage": 32.5,
        "num_matches": 5,
        "matches": [...]
      }
    ]
  },
  "report_json": "reports/document_plagiarism_report.json",
  "report_html": "reports/document_plagiarism_report.html"
}
```

### GET `/api/status`
Get current system status.

### GET `/api/report/json/{filename}`
Download JSON report.

### GET `/api/report/html/{filename}`
Download HTML report.

### DELETE `/api/reset`
Clear all data and reset system.

## Algorithm Overview

### Step 1: Text Extraction
- Extract raw text from PDF using PyMuPDF
- Normalize: lowercase, whitespace cleanup, preserve paragraphs

### Step 2: Chunking
- Sliding window: 300 tokens, 50 token overlap
- Generates overlapping text segments for granular analysis

### Step 3: Fingerprinting (MinHash)
- Generate 5-gram shingles from each chunk
- Compute MinHash signature (128 permutations)
- Fast approximate matching via LSH

### Step 4: Embeddings
- Encode chunks using `sentence-transformers/all-mpnet-base-v2`
- Model provides 768-dimensional dense vectors
- Captures semantic meaning, not just syntax

### Step 5: Vector Indexing (FAISS)
- Index embeddings in FAISS (Flat index, cosine similarity)
- Enable fast nearest-neighbor search

### Step 6: Hybrid Similarity
```
final_score = 0.4 * minhash_jaccard + 0.6 * embedding_cosine
```
- Combines surface-level and semantic similarity
- Balanced approach for different plagiarism types

### Step 7: Aggregation
- For each target chunk, find top matches in sources
- Aggregate chunk scores into document-level similarity
- Compute plagiarism percentages

## Example Workflow

**Using Quick Start Script (Easiest):**

**Windows:**
```bash
# Just double-click run.bat or run in PowerShell
run.bat
```

**macOS/Linux:**
```bash
bash run.sh
```

The script will automatically set up the environment and start the server. Then open another terminal:

```bash
# Test the API
curl -X POST http://localhost:8000/api/initialize

# Upload source PDF
curl -F "file=@data/sources/source1.pdf" \
  http://localhost:8000/api/upload-source

# Upload target PDF
curl -F "file=@data/target/document.pdf" \
  http://localhost:8000/api/upload-target

# Run plagiarism check
curl -X POST http://localhost:8000/api/check \
  -H "Content-Type: application/json" \
  -d '{"target_filename": "document.pdf"}'

# View HTML report
# Windows: start reports/document_plagiarism_report.html
# macOS: open reports/document_plagiarism_report.html
# Linux: xdg-open reports/document_plagiarism_report.html
```

---

**Manual Setup (Alternative):**

```bash
# 1. Prepare data
mkdir -p data/target data/sources
cp research_paper.pdf data/target/
cp *.pdf data/sources/

# 2. Start API server
python app/main.py

# 3. In another terminal, test with curl
curl -X POST http://localhost:8000/api/initialize

curl -F "file=@data/target/research_paper.pdf" \
  http://localhost:8000/api/upload-target

curl -F "file=@data/sources/source1.pdf" \
  http://localhost:8000/api/upload-source

curl -X POST http://localhost:8000/api/check \
  -H "Content-Type: application/json" \
  -d '{"target_filename": "research_paper.pdf"}'

# 4. View HTML report
open reports/research_paper_plagiarism_report.html
```

## Performance Notes

**Single Document Check: ~2-5 seconds** (depending on PDF size)
- Extraction: ~0.5s
- Chunking: ~0.1s
- Fingerprinting: ~0.5s
- Embedding generation: ~1-2s
- FAISS search: ~0.5s
- Report generation: ~0.1s

**Memory Usage:**
- Model: ~500 MB (Sentence Transformers)
- FAISS Index: ~100 MB per 1000 chunks (~1 PDF)
- Runtime: ~1-2 GB total

**Optimization Tips:**
- Use batch processing for multiple uploads
- Tune `SIMILARITY_THRESHOLD` for your use case
- Filter results by plagiarism_percentage > 20% to reduce false positives

## Limitations & Known Issues

1. **Language**: Optimized for English. Other languages may have lower accuracy.

2. **PDF Quality**: Scanned PDFs (images) are not supported. OCR needed separately.

3. **Chart/Table Detection**: Text-only extraction. Visual similarity not detected.

4. **Paraphrasing**: Semantic model may miss heavily paraphrased text. Adjust `MINHASH_WEIGHT` higher for string-level matches.

5. **Model Size**: First run downloads ~500 MB embedding model.

## Troubleshooting

### Issue: "CUDA not available" but want GPU
**Solution:**
```bash
pip uninstall faiss-cpu
pip install faiss-gpu
```

### Issue: Model download timeout
**Solution:**
```bash
# Set cache directory
export HF_HOME=/path/to/cache
python -c "from sentence_transformers import SentenceTransformer; ..."
```

### Issue: Out of memory
**Solution:**
- Reduce `EMBEDDING_BATCH_SIZE` in config.py
- Process sources in smaller batches
- Reduce `CHUNK_SIZE_TOKENS`

### Issue: Low accuracy
**Solutions:**
- Increase `MINHASH_NUM_PERM` (e.g., 256)
- Lower `SIMILARITY_THRESHOLD` (e.g., 0.3)
- Use different embedding model (e.g., `all-mpnet-base-v2` or `paraphrase-MiniLM`)

## Contributing

Contributions welcome! Areas for improvement:

- [x] Core pipeline (✓ complete)
- [x] FastAPI integration (✓ complete)
- [ ] spaCy NLP enhancements
- [ ] OCR support for scanned PDFs
- [ ] Multi-language support
- [ ] Parallel processing
- [ ] Web UI dashboard

## License

MIT License. See LICENSE for details.

## References

- **datasketch**: https://github.com/ekzhu/datasketch
- **Sentence Transformers**: https://www.sbert.net/
- **FAISS**: https://github.com/facebookresearch/faiss
- **PyMuPDF**: https://pymupdf.readthedocs.io/

## Support

For issues:
1. Check `config.py` settings
2. Review logs (`LOG_LEVEL=DEBUG` for verbose output)
3. Ensure PDFs are valid and readable
4. Check disk space for model caching

---

**Built with ❤️ using open-source tools. No cloud, no subscriptions, fully local.**
