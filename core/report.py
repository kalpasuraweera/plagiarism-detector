"""
Report generation module for JSON and HTML output.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional
from jinja2 import Template

logger = logging.getLogger(__name__)


def generate_json_report(
    plagiarism_data: dict,
    output_path: str | Path,
) -> Path:
    """
    Generate JSON plagiarism report.

    Args:
        plagiarism_data: Plagiarism scores from PlagiarismScorer.
        output_path: Path where to save JSON report.

    Returns:
        Path to generated JSON file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    report = {
        "timestamp": datetime.now().isoformat(),
        "target_file": plagiarism_data.get("target_file"),
        "overall_similarity_score": plagiarism_data.get("overall_similarity_score", 0.0),
        "overall_plagiarism_percentage": plagiarism_data.get(
            "overall_plagiarism_percentage", 0.0
        ),
        "num_chunks_analyzed": plagiarism_data.get("num_chunks", 0),
        "sources": plagiarism_data.get("sources", []),
    }

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        logger.info(f"JSON report saved to {output_path}")
        return output_path
    except Exception as e:
        logger.error(f"Failed to save JSON report: {e}")
        raise


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Plagiarism Report - {{ target_file }}</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f5f5f5;
            color: #333;
            line-height: 1.6;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 8px;
            margin-bottom: 30px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        
        .header h1 {
            margin-bottom: 10px;
            font-size: 2.5em;
        }
        
        .header .metadata {
            font-size: 0.95em;
            opacity: 0.95;
        }
        
        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .summary-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            text-align: center;
        }
        
        .summary-card h3 {
            color: #667eea;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }
        
        .summary-card .value {
            font-size: 2em;
            font-weight: bold;
            color: #333;
        }
        
        .summary-card .value.high {
            color: #e74c3c;
        }
        
        .summary-card .value.medium {
            color: #f39c12;
        }
        
        .summary-card .value.low {
            color: #27ae60;
        }
        
        .progress-bar {
            width: 100%;
            height: 20px;
            background: #ecf0f1;
            border-radius: 10px;
            overflow: hidden;
            margin-top: 10px;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #27ae60, #f39c12, #e74c3c);
            width: 0%;
            transition: width 0.3s ease;
        }
        
        .sources {
            margin-bottom: 30px;
        }
        
        .sources h2 {
            margin-bottom: 20px;
            color: #333;
            font-size: 1.5em;
        }
        
        .source-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 15px;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            border-left: 4px solid #667eea;
        }
        
        .source-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }
        
        .source-filename {
            font-weight: bold;
            font-size: 1.1em;
            color: #333;
        }
        
        .source-stats {
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
        }
        
        .stat {
            display: flex;
            flex-direction: column;
            align-items: center;
        }
        
        .stat-value {
            font-size: 1.3em;
            font-weight: bold;
            color: #667eea;
        }
        
        .stat-label {
            font-size: 0.85em;
            color: #666;
            margin-top: 5px;
        }
        
        .matches {
            margin-top: 15px;
            border-top: 1px solid #ecf0f1;
            padding-top: 15px;
        }
        
        .match {
            padding: 10px;
            background: #f9f9f9;
            border-radius: 4px;
            margin-bottom: 10px;
            font-size: 0.95em;
        }
        
        .match-header {
            font-weight: bold;
            margin-bottom: 5px;
            color: #333;
        }
        
        .match-snippet {
            background: white;
            padding: 8px;
            border-left: 3px solid #667eea;
            margin-top: 5px;
            font-style: italic;
            color: #555;
            line-height: 1.5;
        }
        
        .match-scores {
            font-size: 0.85em;
            color: #666;
            margin-top: 5px;
        }
        
        .footer {
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 0.9em;
        }
        
        .alert {
            padding: 12px 20px;
            border-radius: 4px;
            margin-bottom: 20px;
        }
        
        .alert-high {
            background: #fadbd8;
            border-left: 4px solid #e74c3c;
            color: #c0392b;
        }
        
        .alert-low {
            background: #d5f5e3;
            border-left: 4px solid #27ae60;
            color: #196f3d;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Plagiarism Detection Report</h1>
            <div class="metadata">
                <p><strong>Document:</strong> {{ target_file }}</p>
                <p><strong>Generated:</strong> {{ timestamp }}</p>
            </div>
        </div>
        
        {% if overall_plagiarism_percentage >= 50 %}
        <div class="alert alert-high">
            ⚠️ <strong>High plagiarism detected:</strong> 
            {{ "%.1f"|format(overall_plagiarism_percentage) }}% similarity found
        </div>
        {% elif overall_plagiarism_percentage >= 20 %}
        <div class="alert alert-high">
            ⚠️ <strong>Moderate plagiarism detected:</strong> 
            {{ "%.1f"|format(overall_plagiarism_percentage) }}% similarity found
        </div>
        {% else %}
        <div class="alert alert-low">
            ✓ <strong>Low plagiarism:</strong> 
            {{ "%.1f"|format(overall_plagiarism_percentage) }}% similarity found
        </div>
        {% endif %}
        
        <div class="summary">
            <div class="summary-card">
                <h3>Overall Similarity</h3>
                <div class="value {% if overall_plagiarism_percentage >= 50 %}high{% elif overall_plagiarism_percentage >= 20 %}medium{% else %}low{% endif %}">
                    {{ "%.1f"|format(overall_plagiarism_percentage) }}%
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {{ overall_plagiarism_percentage }}%;"></div>
                </div>
            </div>
            
            <div class="summary-card">
                <h3>Similarity Score</h3>
                <div class="value">
                    {{ "%.3f"|format(overall_similarity_score) }}
                </div>
            </div>
            
            <div class="summary-card">
                <h3>Chunks Analyzed</h3>
                <div class="value">
                    {{ num_chunks_analyzed }}
                </div>
            </div>
            
            <div class="summary-card">
                <h3>Sources Checked</h3>
                <div class="value">
                    {{ sources|length }}
                </div>
            </div>
        </div>
        
        {% if sources %}
        <div class="sources">
            <h2>Detailed Source Analysis</h2>
            
            {% for source in sources %}
            <div class="source-card">
                <div class="source-header">
                    <div class="source-filename">{{ source.file }}</div>
                    <div class="source-stats">
                        <div class="stat">
                            <div class="stat-value">{{ "%.1f"|format(source.plagiarism_percentage) }}%</div>
                            <div class="stat-label">Match %</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">{{ "%.3f"|format(source.similarity_score) }}</div>
                            <div class="stat-label">Score</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">{{ source.num_matches }}</div>
                            <div class="stat-label">Matches</div>
                        </div>
                    </div>
                </div>
                
                {% if source.matches %}
                <div class="matches">
                    <strong>Top Matches:</strong>
                    {% for match in source.matches[:3] %}
                    <div class="match">
                        <div class="match-header">Match {{ loop.index }}</div>
                        <div class="match-snippet">
                            Chunk: {{ match.source_chunk[:100] }}...
                        </div>
                        <div class="match-scores">
                            • MinHash: {{ "%.3f"|format(match.minhash_score) }} 
                            • Embedding: {{ "%.3f"|format(match.embedding_score) }}
                            • Hybrid: {{ "%.3f"|format(match.hybrid_score) }}
                        </div>
                    </div>
                    {% endfor %}
                </div>
                {% endif %}
            </div>
            {% endfor %}
        </div>
        {% else %}
        <div class="alert alert-low">
            No plagiarism detected across any sources.
        </div>
        {% endif %}
        
        <div class="footer">
            <p>This report was generated by Plagiarism Detector (Local)</p>
            <p>All analysis performed offline using MinHash + Sentence Transformers</p>
        </div>
    </div>
</body>
</html>
"""


def generate_html_report(
    plagiarism_data: dict,
    output_path: str | Path,
) -> Path:
    """
    Generate HTML plagiarism report with highlighted passages.

    Args:
        plagiarism_data: Plagiarism scores from PlagiarismScorer.
        output_path: Path where to save HTML report.

    Returns:
        Path to generated HTML file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    template = Template(HTML_TEMPLATE)

    html_content = template.render(
        target_file=plagiarism_data.get("target_file"),
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        overall_similarity_score=plagiarism_data.get("overall_similarity_score", 0.0),
        overall_plagiarism_percentage=plagiarism_data.get(
            "overall_plagiarism_percentage", 0.0
        ),
        num_chunks_analyzed=plagiarism_data.get("num_chunks", 0),
        sources=plagiarism_data.get("sources", []),
    )

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        logger.info(f"HTML report saved to {output_path}")
        return output_path
    except Exception as e:
        logger.error(f"Failed to save HTML report: {e}")
        raise


def generate_reports(
    plagiarism_data: dict,
    output_dir: str | Path,
    target_filename: str,
) -> tuple[Path, Path]:
    """
    Generate both JSON and HTML reports.

    Args:
        plagiarism_data: Plagiarism scores from PlagiarismScorer.
        output_dir: Directory to save reports.
        target_filename: Name of target file (without extension).

    Returns:
        Tuple of (json_path, html_path).
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    base_name = target_filename.replace(".pdf", "")

    json_path = output_dir / f"{base_name}_plagiarism_report.json"
    html_path = output_dir / f"{base_name}_plagiarism_report.html"

    json_file = generate_json_report(plagiarism_data, json_path)
    html_file = generate_html_report(plagiarism_data, html_path)

    logger.info(f"Reports generated: {json_file}, {html_file}")

    return json_file, html_file
