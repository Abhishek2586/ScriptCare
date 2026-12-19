# ScriptCare Deployment Guide

This guide provides instructions on how to deploy the ScriptCare application using Docker. This ensures that the Python dependencies, OpenCV libraries, and Node.js frontend are correctly containerized and will run consistently across environments.

## Prerequisites
- **Docker**: Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) for your OS (Windows/Mac) or Docker Engine for Linux.
- **Docker Compose**: Usually included with Docker Desktop.
- **GPU (Optional but Recommended)**: To use NVIDIA GPUs inside Docker, you must install the NVIDIA Container Toolkit.

## Deployment Steps

1. **Environment Configuration**:
   Copy `.env.example` to `.env`, then set a unique JWT secret and any API keys you need. Do not commit `.env`. Generate a JWT secret, for example, with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Docker Compose refuses to start the backend without `SCRIPTCARE_JWT_SECRET`.
   ```env
   SCRIPTCARE_JWT_SECRET=your-generated-random-secret
   ```
   Set `SCRIPTCARE_CORS_ORIGINS` to the comma-separated browser origins that should access the API. The Render blueprint generates a JWT secret and allows its configured frontend origin.

2. **Start the Application**:
   - **On Windows**: Double-click the `start_docker.bat` script, or run it from the command line:
     ```cmd
     .\start_docker.bat
     ```
   - **On Linux/Mac (or Windows Terminal)**:
     ```bash
     docker-compose up --build -d
     ```

3. **Verify the Deployment**:
   - **Frontend**: Open a web browser and navigate to `http://localhost`. The React UI should appear.
   - **Backend API Docs**: Navigate to `http://localhost:8000/docs` to see the FastAPI Swagger UI and ensure the backend is healthy.

4. **Monitoring Logs**:
   To view the logs of the running containers (helpful if the pipeline fails or an error occurs):
   ```bash
   docker-compose logs -f
   ```
   To view logs for a specific service:
   ```bash
   docker-compose logs -f backend
   ```

5. **Stopping the Application**:
   To stop the containers without destroying the volumes (data):
   ```bash
   docker-compose down
   ```

## Storage Volumes
The `docker-compose.yml` mounts the data and model directories and a named volume for runtime data:
- `./data` -> `/app/data` (Datasets and raw data)
- `scriptcare-db` -> `/app/results` (SQLite database, uploads, generated reports, and crops)
- `./models` -> `/app/models` (YOLO and TrOCR weights)

*Note: The SQLite database is created on first startup and stored in the named volume. Uploads and generated reports are runtime data and are intentionally excluded from Git.*
