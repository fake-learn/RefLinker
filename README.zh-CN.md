<div align="center">

# RefLinker

**为 PDF 论文中的数字引用自动补充内部跳转链接。**

<p>
  <img alt="CLI" src="https://img.shields.io/badge/Interface-CLI-1f883d">
  <img alt="PyMuPDF" src="https://img.shields.io/badge/Powered%20by-PyMuPDF-f59e0b">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-8250df">
</p>

<p>
  <a href="./README.md">English</a> | 简体中文
</p>

</div>

> 一个轻量级 Python 命令行工具，用来扫描 PDF 中的数字引用，并把正文中的引用编号链接到对应的参考文献条目。

## ✨ 概览

有些较老的学术 PDF，以及一些导出时没有附带内部引用链接的 PDF，虽然能看到引用编号，但并没有可用的内部跳转。遇到这种情况时，读者往往得在正文和文末参考文献之间反复前后翻找，只为了确认一条引用对应的来源。`RefLinker` 的作用就是把正文里的数字引用链接到参考文献列表，让阅读和查找文献更顺手。

这个项目最适合带可选中文本层、且采用数字编号引用风格的论文 PDF。

## 🚀 功能特性

- 支持 `[1]`、`[1, 2]`、`[1-5]`、`[1]-[5]` 等数字引用格式
- 能识别 `References` 或 `Bibliography` 标题下的参考文献区
- 即使没有明确标题，也会尝试回退识别连续编号的参考文献块
- 支持命令行一次处理一个或多个 PDF
- 支持按目录递归批量处理 PDF，并写入独立输出目录
- 可选给已链接的引用编号加黄色高亮
- 输出新 PDF，不覆盖原始文件

## ⚡ 快速开始

```bash
python reflinker.py input.pdf
```

默认输出文件名为 `原文件名.linked.pdf`，不会覆盖原 PDF。

## 📦 依赖

```bash
pip install pymupdf
```

## 🛠️ 用法

### 基本用法

```bash
python reflinker.py input.pdf
```

### 指定输出路径

```bash
python reflinker.py input.pdf --output output.linked.pdf
```

### 给引用加高亮

```bash
python reflinker.py input.pdf --highlight
```

### 一次处理多个 PDF

```bash
python reflinker.py paper1.pdf paper2.pdf paper3.pdf
```

### 批量处理一个目录

```bash
python reflinker.py --input-dir ./papers
```

这会递归扫描 `./papers`，并默认把结果写到 `./papers-linked`。

### 批量处理并指定输出目录

```bash
python reflinker.py --input-dir ./papers --output-dir ./papers-linked
```

## 📚 命令行参数

```text
usage: RefLinker [-h] [-o OUTPUT] [--input-dir INPUT_DIR] [--output-dir OUTPUT_DIR]
                 [--highlight] [inputs ...]
```

| 参数 | 说明 |
| --- | --- |
| `inputs` | 一个或多个输入 PDF 文件 |
| `-o`, `--output` | 自定义输出路径，只能在单个输入文件时使用 |
| `--input-dir` | 递归处理某个目录下的全部 PDF |
| `--output-dir` | 批量模式输出目录，只能和 `--input-dir` 一起使用 |
| `--highlight` | 给已链接的引用编号添加黄色高亮 |

### 模式规则

- `inputs` 和 `--input-dir` 二选一，不能同时使用
- `--output` 只适用于单文件模式
- `--output-dir` 只能和 `--input-dir` 一起使用
- 目录模式会递归扫描，并保留原始相对目录结构
- 批量输出位置如果已有同名文件，会直接覆盖

## 🧾 输出示例

处理完成后，脚本会打印类似下面的摘要：

```text
input.pdf -> input.linked.pdf | references=42 links=118 appendix_links=9
```

启用 `--highlight` 后，还会额外显示高亮数量：

```text
input.pdf -> input.linked.pdf | references=42 links=118 appendix_links=9 highlights=118
```

## ✅ 适用的 PDF

`RefLinker` 在以下场景效果最好：

- PDF 有可选择的文本层，而不是纯扫描图片
- 正文使用数字编号引用风格
- 参考文献条目形如 `[1] ...`
- 参考文献区结构相对规整
- 批处理输入文件位于结构稳定的目录树中

## ⚠️ 限制

- 不支持 `(Smith, 2024)` 这类作者-年份引用风格
- 依赖可见文本层中的编号参考文献
- 复杂版式可能会降低识别准确率
- 扫描版 PDF 或 OCR 很差的 PDF 可能完全无法处理

## 🤝 贡献

欢迎提交 Issue 和 Pull Request。

## 📄 许可

本项目基于 MIT License 发布。详见 [`LICENSE`](./LICENSE)。

> ⭐ 如果这个项目对你有帮助，欢迎给个 Star！
