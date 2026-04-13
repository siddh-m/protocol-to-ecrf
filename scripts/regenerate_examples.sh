#!/bin/bash
# Regenerate committed example outputs under examples/ from the synthetic fixtures.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

EXAMPLE_DIR="examples/synthetic-oncology-phase2"
INPUT="tests/fixtures/protocols/synthetic/minimal_oncology.docx"

mkdir -p "$EXAMPLE_DIR"
cp "$INPUT" "$EXAMPLE_DIR/input.docx"

uv run protocol2ecrf parse "$INPUT" --out "$EXAMPLE_DIR" 2>&1 | tee "$EXAMPLE_DIR/run.log"

echo ""
echo "Regenerated examples under $EXAMPLE_DIR:"
ls -la "$EXAMPLE_DIR"
