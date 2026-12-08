FinOps-Aware Serverless AI Inference Framework
A multi-tier serverless inference architecture on AWS (ap-south-1) that dynamically routes requests between high-fidelity and cost-optimized transformer workers based on real-time budget consumption, workload complexity, and latency SLA thresholds.

Architecture Overview
The system follows a hub-and-spoke routing model orchestrated by a native Python Lambda logic controller:

finops-gateway (Logic Controller / Native Python Lambda): Evaluates live AWS Budgets spend (boto3 Budgets client), payload length heuristics, and recent latency/SLA feedback before invoking a downstream worker.

heavy-worker (OCI Container on AWS Lambda): Runs sshleifer/distilbart-cnn-12-6 with 2048 MB memory allocation (5.34 GB container image stored in Amazon ECR) for higher-capacity text summarization/generation tasks.

eco-worker (OCI Container on AWS Lambda): Runs huawei-noah/TinyBERT_General_4L_312D with 512 MB memory allocation (3.72 GB container image stored in Amazon ECR) for low-cost, low-latency sequence classification / fallback routing.

Amazon ECR: Stores OCI-compliant container images and de-duplicates/caches shared base runtime layers (~3.7 GB) across worker builds while isolating model weights on top layers.

Amazon DynamoDB & CloudWatch: Captures inference telemetry (FinOpsInferenceLogs), supports SLA/routing visibility, and provides monitoring metrics/dashboards.

Repository & Project Artifacts
Dockerfile: Builds OCI-compliant worker images from AWS's Lambda Python base image, installs dependencies (requirements.txt), sets MODEL_NAME via build arguments, and pre-downloads Hugging Face model/tokenizer artifacts during docker build so weights are baked into image layers rather than pulled at runtime.

handler.py: Unified Lambda inference entrypoint that initializes the Hugging Face pipeline at module scope (caching in memory across warm invocations) and executes inference inside lambda_handler(event, context).

requirements.txt: Specifies runtime dependencies (transformers, CPU torch, sentencepiece==0.1.99).

test_models.py: Local baseline script for comparing model load and inference times prior to containerization and cloud deployment.

load.py: Local multi-threaded benchmarking harness (ThreadPoolExecutor + boto3) that invokes finops-gateway with varied payload sizes, handles transient errors/throttling via retries with exponential backoff and jitter, calculates estimated Cost_USD from memory tier and duration, and logs results to DynamoDB and CSV.

Key Experimental & FinOps Takeaways
Tiered Memory Economics: Switching from the 2048 MB Heavy worker to the 512 MB Eco worker reduces per-second GB-second compute cost by 75% while lowering latency and cold-start overhead.

Cold Starts & Warm Stabilization: Containerized transformer workers incur initialization delays on cold starts and can experience burst concurrency throttling (429) before warm containers stabilize; combining gateway routing policies with client-side retry/backoff + jitter enables reliable execution under load.

Setup & Deployment Summary
Local Baseline: Run test_models.py to verify model behavior and timing locally.

Build & Push Worker Images: Build Heavy and Eco images with Dockerfile and handler.py, authenticate with Amazon ECR (aws ecr get-login-password), tag images with ECR URIs, and push to ap-south-1 repositories.

Provision Lambdas & IAM: Deploy heavy-worker and eco-worker from ECR images and create finops-gateway with least-privilege IAM permissions for AWS Budgets read access, Lambda invocation, and DynamoDB/CloudWatch logging.

Benchmark: Run load.py against finops-gateway and inspect DynamoDB records and exported CSV benchmark files.
