---
name: sigmaos-web-suite-standards
description: Standards for SigmaOS offline-first, zero-CDN web-based professional and profession-based tools (Office, BI, Craft, CRM/ERP, Data Science, ML/DL, RDBMS, App Environments).
---

# SigmaOS Offline-First Web Suite Standards

## 1. Core Architecture & Security
- **Zero-CDN & 100% Offline**: Never depend on external CDNs, remote fonts, or cloud APIs. Embed all HTML/CSS/JS/SVG/WASM assets locally (e.g., via `include_str!` in Rust or standalone `dist/` PWA bundles).
- **PWA & Persistence**: Include `manifest.webmanifest`, cache-first `sw.js` Service Worker, debounced `localStorage`/`IndexedDB` autosave, checksummed crash-recovery snapshots, and JSON workspace backup/restore.
- **Unified UX & Security**: Command Palette (`Ctrl+K`), Light/Dark theme, print-to-PDF stylesheets, keyboard shortcuts, strict CSP (`X-Content-Type-Options: nosniff`), and zero unsafe `innerHTML` with untrusted input.
- **Cross-Platform Build Targets**: Support `x86-64`, `ARM64`, `Raspberry Pi`, and `RISC-V` (`RISC-I..IV` / `RISC-V`) targets with reproducible builds.

## 2. Clean-Room Professional Tool Domains (Internal Benchmarks)
- **Office, Docs & PDF Suites**: `BetterOffice` (Diagrams, Documents, Spreadsheets, Slides), `GenOffice` (Docs, HTML, Markdown, PDF, Sheet, Slides), `iLoveAPI`/`iLoveIMG`/`iLovePDF`/`iLoveSign`, LibreOffice/OpenOffice & OnlyOffice parity (`SigmaOS-office-web`, `SigmaOS-office`, `SigmaOS-betteroffice`, `SigmaOS-genoffice`, `SigmaOS-ilovepdf`).
- **Craft & Creative**: 3D, Animation, Art, CAD, CraftLibs, Deck, Design, Effects, Fig, Film, Font, Grid, Light, PDF, Photo, Print, Sound, Vector, Voice, Word.
- **Big Data, Data Science, ML/DL & EDA**: Distributed compute (`Flink`/`Spark`/`DuckDB`/`Trino` parity), ETL/pipelines (`Airflow`/`dbt`/`NiFi`/`Hadoop` parity), BI & dashboards (`Superset`/`Metabase`/`Grafana`/`Looker`/`PowerBI`/`Tableau` parity), DataFrames & ML (`Pandas`/`Polars`/`PyTorch`/`scikit-learn`/`TensorFlow`/`Statsmodels` parity), Notebooks (`Jupyter`/`Colab`/`KNIME` parity), EDA (`Altair`/`Bokeh`/`ggplot2`/`Matplotlib`/`Seaborn`/`Plotly`), and RDBMS (`PostgreSQL`/SQL browsers).
- **Browsers, Email & Desktop**: Privacy-hardened browser profiles, local email clients, `Deskland` desktop environment, and `DOS` (`FreeDOS`/`ReactOS`) compatibility layers.
- **App Environments & GUI Platforms**: Wine/Bottles/CrossOver/Lutris/Proton/VirtualBox/WinBoat bridges (`SigmaOS-webapp-manager`) and native/webview GUI toolkits (`GTK`/`gtk-rs`/`Qt`/`Tauri`/`egui`/`GPUI`/`SDL2`/`Flutter`/`Wx`).
