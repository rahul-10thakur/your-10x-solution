# StudyFlow design

## Goal

Help engineering students organize exam subjects, syllabus topics and study progress, then generate a downloadable preparation report.

## Components

- FastAPI routes expose registration, login, subjects, topics, progress and reports.
- SQLite persists users, subjects, topics and report job state.
- Authentication uses password hashing and signed expiring tokens.
- A background worker handles report generation outside the original request.
- ReportLab creates a downloadable PDF summary.

## Scope boundaries

This version is a local demo. It does not include a mobile application, hosted production deployment, real payment flow or public multi-instance worker infrastructure.
