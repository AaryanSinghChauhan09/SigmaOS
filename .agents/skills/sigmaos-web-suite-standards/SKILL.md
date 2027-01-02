---
name: sigmaos-web-suite-standards
description: Standards for SigmaOS offline-first, zero-CDN web-based professional and profession-based tools (Office, BI, Craft, CRM/ERP, Data Science, App Environments).
---

# SigmaOS Offline-First Web Suite Standards

## 1. Core Architecture
- **Zero-CDN & 100% Offline**: Never depend on external CDNs, remote fonts, or cloud APIs. Embed all HTML/CSS/JS/SVG/WASM assets locally (e.g., via `include_str!` in Rust or standalone `dist/` PWA bundles).
- **PWA & Persistence**: Include `manifest.webmanifest`, cache-first `sw.js` Service Worker, debounced `localStorage`/`IndexedDB` autosave, checksummed crash-recovery snapshots, and JSON workspace backup/restore.
- **Unified UX**: Command Palette (`Ctrl+K`), Light/Dark theme, print-to-PDF stylesheets, and clean keyboard shortcuts.

## 2. Professional Tool Domains (Parity Targets)
- **Office & Documents**: Docs, Sheets (formula engine + CSV), Slides (presenter mode), Diagrams, Forms, PDF/IMG/Sign tools (`SigmaOS-office-web`, `SigmaOS-office`, `SigmaOS-betteroffice`, `SigmaOS-genoffice`, `SigmaOS-ilovepdf`).
- **Business & ERP/CRM**: Kanban/Tasks, CRM Pipeline, Invoicing/Quotes, Notes.
- **BI, Data & Notebooks**: Local SQL/DuckDB/RDBMS browser, ETL/wrangling pipelines, interactive charts/EDA, notebook runner.
- **Craft & Creative**: Vector, Photo, Audio, Video, 3D, CAD, Font, Design, Print tools.
- **App Environments & Platforms**: Wine/Bottles/Proton/VM/WebView bridges (`SigmaOS-webapp-manager`, `SigmaOS-pywebview`).
