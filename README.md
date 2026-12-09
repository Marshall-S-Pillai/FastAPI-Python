# FastAPI-Python

Advanced real-time FastAPI application designed for learning modern API development and DevOps practices.

**Inspired by 2026 FastAPI demos**: real-time charts (SSE/WebSockets), monitoring dashboards, cloud-native deployments on AWS ECS/EKS, observability with Prometheus, and the latest FastAPI 0.166.0 lifespan features.

Perfect for a DevOps engineer with 3+ years experience who wants to understand APIs from both development and operations perspectives: async concurrency, health checks, metrics, containerization, orchestration, and cloud deployment.

## Features

- **Real-time WebSocket** `/ws/metrics`: Streams live system metrics (CPU, memory, active connections)
- **Server-Sent Events (SSE)** `/stream/events`: Alternative streaming pattern
- **Prometheus metrics** `/metrics`: Ready for scraping
- **Health & Readiness** `/health`, `/ready`: Kubernetes-friendly probes
- **Lifespan management**: Background metrics collector using FastAPI lifespan (latest 0.166.0 patterns)
- **Automatic OpenAPI docs** at `/docs` and `/redoc`
- Docker + docker-compose for local development
- Kubernetes manifests
- GitHub Actions CI (tests + lint)
- Structured logging

## Tech Stack (as of Dec 9, 2026)

- Python 3.12+
- FastAPI 0.166.0 (with lifespan dependencies support)
- Uvicorn 0.56.0
- psutil for system metrics
- prometheus-client
- Docker, Kubernetes, GitHub Actions

## Project Structure

```
.
├── app/
│   └── main.py          # FastAPI application
├── k8s/
│   ├── deployment.yaml
│   └── service.yaml
├── .github/workflows/
│   └── ci.yml
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── tests/
│   └── test_main.py
└── README.md
```

## How to Run Locally

### Option 1: Virtual Environment (recommended for learning)

```bash
# Clone the repo
git clone https://github.com/Marshall-S-Pillai/FastAPI-Python.git
cd FastAPI-Python

# Create and activate venv
python3.12 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open:
- Interactive docs: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Metrics: http://localhost:8000/metrics
- SSE: http://localhost:8000/stream/events (use browser or curl)

**Test WebSocket**:
```bash
# Install wscat: npm install -g wscat
wscat -c ws://localhost:8000/ws/metrics
```
You should see JSON metrics every ~2 seconds.

### Option 2: Docker Compose (closer to production)

```bash
docker compose up --build
```

Access the same endpoints on port 8000.

## How to Run on AWS

This project is designed to be deployed as a containerized service. Here are the recommended paths for a DevOps engineer:

### 1. AWS App Runner (simplest, serverless containers)

1. Build and push image to Amazon ECR:
   ```bash
   aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
   docker build -t fastapi-python .
   docker tag fastapi-python:latest <account>.dkr.ecr.us-east-1.amazonaws.com/fastapi-python:latest
   docker push <account>.dkr.ecr.us-east-1.amazonaws.com/fastapi-python:latest
   ```
2. Create App Runner service pointing to the ECR image.
3. Set port 8000.
4. App Runner provides HTTPS endpoint automatically.

### 2. Amazon ECS Fargate (more control)

1. Push image to ECR (same as above).
2. Create ECS cluster, task definition (use the Dockerfile CMD), service with ALB.
3. Configure target group health checks to `/health`.
4. Enable autoscaling based on CPU or request count.

### 3. Amazon EKS (Kubernetes)

1. Push image to ECR.
2. Update `k8s/deployment.yaml` with your ECR image URI.
3. Apply manifests:
   ```bash
kubectl apply -f k8s/
   ```
4. The Service is LoadBalancer type — get the external IP and access the API.
5. Add HorizontalPodAutoscaler, Ingress (ALB or Nginx), and ServiceMonitor for Prometheus Operator.

### Observability Tips

- Scrape `/metrics` with Prometheus.
- Use the WebSocket endpoint for live dashboards (frontend with Chart.js or Grafana faro).
- Logs go to stdout → CloudWatch / Loki.
- Health probes are already configured in the K8s manifests.

## Learning Path for DevOps Engineers

1. **Understand the API contract**: Explore `/docs`, try all endpoints.
2. **Real-time patterns**: Compare WebSocket vs SSE. Notice connection management.
3. **Observability**: Hit `/metrics`, see Prometheus format. Think about alerting on high CPU.
4. **Containerization**: Build the image, inspect layers, run with resource limits.
5. **Orchestration**: Deploy to local K8s (kind/minikube) or EKS. Watch readiness gates.
6. **CI/CD**: Look at `.github/workflows/ci.yml`. Extend it to build/push images.
7. **Scaling**: The WebSocket manager is in-memory — for multi-replica you need Redis pub/sub (next exercise!).
8. **Security**: Add JWT auth, rate limiting, CORS for production.

## Next Steps / Extensions

- Add Redis for multi-instance WebSocket broadcasting
- Integrate SQLAlchemy + PostgreSQL
- Add authentication (OAuth2 / JWT)
- Background tasks with Celery or ARQ
- Full Terraform for AWS deployment
- OpenTelemetry tracing

## License

MIT
