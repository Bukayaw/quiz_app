# myapp

## Backend deployment

The FastAPI backend requires these environment variables:

- `DATABASE_URL`: PostgreSQL connection string used by `python_backend/database/connection.py`.
- `CORS_ORIGINS`: Comma-separated frontend origins allowed by CORS, if needed for a deployed web build.

Example local configuration:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE
CORS_ORIGINS=https://your-flutter-site.example
```

On Render, add `DATABASE_URL` in the service's Environment settings and redeploy. The dashboard endpoint is `GET /dashboard/stats`.

A new Flutter project.

## Getting Started

This project is a starting point for a Flutter application.

A few resources to get you started if this is your first Flutter project:

- [Learn Flutter](https://docs.flutter.dev/get-started/learn-flutter)
- [Write your first Flutter app](https://docs.flutter.dev/get-started/codelab)
- [Flutter learning resources](https://docs.flutter.dev/reference/learning-resources)

For help getting started with Flutter development, view the
[online documentation](https://docs.flutter.dev/), which offers tutorials,
samples, guidance on mobile development, and a full API reference.
