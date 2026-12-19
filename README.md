# Self-Hosted Open-Model Coding Cost Router

[![CI](https://github.com/nazaa-arch/open-model-coding-cost-router/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/open-model-coding-cost-router/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Router prompt coding **BYOM (Bring Your Own Model)** berbasis Python stdlib-only (tanpa dependensi pip eksternal) yang mengarahkan tugas rutin (*boilerplate*, *docstring*, *unit test*) ke model *open-weight* self-hosted dan tugas kompleks (*architecture*, *security*, *concurrency*, *multi-file*) ke API model *frontier*, lengkap dengan analitik penghematan biaya dan HTTP gateway.

## Fitur Utama / Key Features

- **Prompt Complexity Classifier**: Menilai kompleksitas prompt berdasarkan estimasi token, jumlah referensi file, serta sinyal teknis kompleks vs rutin.
- **Configurable Model Tiers**: Mendukung tier `open_small` (mis. Qwen2.5-Coder 7B), `open_medium` (mis. DeepSeek-Coder-V2 32B), dan `frontier`.
- **Cost-Savings Ledger**: Menghitung biaya aktual vs baseline frontier serta persentase penghematan secara real-time.
- **Zero-Dependency HTTP Gateway**: Endpoint `POST /v1/route`, `GET /metrics`, dan `GET /health` menggunakan `http.server`.

## Penggunaan / Usage

### CLI
```bash
python -m cost_router.cli route "Write docstring and unit tests for parser.py"
python -m cost_router.cli serve --host 127.0.0.1 --port 8080
```

### Unit Tests
```bash
python -m unittest discover -s tests -v
```

## Lisensi
MIT License — Copyright (c) 2026 Muhammad Naza Firmansyah
