<div align="center">

# RefLinker

**Add internal bibliography links to numeric citations in PDF papers.**

<p>
  <img alt="CLI" src="https://img.shields.io/badge/Interface-CLI-1f883d">
  <img alt="PyMuPDF" src="https://img.shields.io/badge/Powered%20by-PyMuPDF-f59e0b">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-8250df">
</p>

<p>
  English | <a href="./README.zh-CN.md">简体中文</a>
</p>

</div>

> A lightweight Python CLI that scans a PDF, finds numeric citations like `[3]`, `[4, 5]`, or `[7]-[9]`, and inserts clickable links to the matching bibliography entries.

## ✨ Overview

Some older academic PDFs, and some PDFs exported without internal reference links, contain visible citation numbers but no usable internal navigation. That often means constantly flipping from the current page to the bibliography and then back again just to check one citation. `RefLinker` fixes that by creating internal PDF links from in-text numeric citations to the corresponding reference entries.

This project works best on academic PDFs with selectable text and numeric citation styles.

## 🚀 Features

- Supports numeric citations such as `[1]`, `[1, 2]`, `[1-5]`, and `[1]-[5]`
- Detects bibliography sections headed by `References` or `Bibliography`
- Falls back to plausible numbered reference blocks when no heading is found
- Processes one or multiple PDF files from the command line
- Recursively processes whole PDF directories with a dedicated output directory
- Can optionally add yellow highlights to linked citation numbers
- Writes output to a new file instead of overwriting the source PDF

## ⚡ Quick Start

```bash
python reflinker.py input.pdf
```

By default, the output file is written as `original_name.linked.pdf`.

## 📦 Requirements

```bash
pip install pymupdf
```

## 🛠️ Usage

### Basic

```bash
python reflinker.py input.pdf
```

### Write to a Custom Output Path

```bash
python reflinker.py input.pdf --output output.linked.pdf
```

### Add Highlight Annotations

```bash
python reflinker.py input.pdf --highlight
```

### Process Multiple PDFs

```bash
python reflinker.py paper1.pdf paper2.pdf paper3.pdf
```

### Batch Process a Directory

```bash
python reflinker.py --input-dir ./papers
```

This scans `./papers` recursively and writes results to `./papers-linked` by default.

### Batch Process a Directory to a Custom Output Directory

```bash
python reflinker.py --input-dir ./papers --output-dir ./papers-linked
```

## 📚 CLI Reference

```text
usage: RefLinker [-h] [-o OUTPUT] [--input-dir INPUT_DIR] [--output-dir OUTPUT_DIR]
                 [--highlight] [inputs ...]
```

| Argument | Description |
| --- | --- |
| `inputs` | One or more input PDF files |
| `-o`, `--output` | Custom output path, only valid for a single input file |
| `--input-dir` | Recursively process all PDF files under one directory |
| `--output-dir` | Batch output directory, only valid with `--input-dir` |
| `--highlight` | Add yellow highlight annotations to linked citation numbers |

### Mode Rules

- Use either positional `inputs` or `--input-dir`, never both
- `--output` only works in single-file mode
- `--output-dir` only works with `--input-dir`
- Directory mode scans recursively and preserves relative subdirectories
- Existing files in batch output locations are overwritten

## 🧾 Example Output

After processing, the script prints a compact summary like:

```text
input.pdf -> input.linked.pdf | references=42 links=118 appendix_links=9
```

When `--highlight` is enabled, the summary also includes highlight counts:

```text
input.pdf -> input.linked.pdf | references=42 links=118 appendix_links=9 highlights=118
```

## ✅ Suitable PDFs

`RefLinker` works best when:

- the PDF has selectable text rather than scanned images
- citations use numeric reference style
- bibliography entries are written as lines like `[1] ...`
- the reference section is reasonably well structured
- batch inputs are organized under a stable directory root

## ⚠️ Limitations

- It does not support author-year citation styles such as `(Smith, 2024)`
- It expects numbered bibliography entries in a visible text layer
- Complex layouts may reduce matching accuracy
- Scanned PDFs or OCR-poor PDFs may fail entirely

## 🤝 Contributing

Issues and pull requests are welcome.

## 📄 License

Released under the MIT License. See [`LICENSE`](./LICENSE).

> ⭐ If this project helps you, please give it a Star!
