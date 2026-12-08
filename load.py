import boto3
import json
import time
import uuid
import random
import csv
import threading
from concurrent.futures import ThreadPoolExecutor

# --- Configuration ---
REGION = 'ap-south-1'
TABLE_NAME = 'FinOpsInferenceLogs'
CSV_FILE = 'finops_benchmarking_results.csv'
FUNCTIONS = ['finops-gateway']
TOTAL_REQUESTS_PER_WORKER = 50
CONCURRENT_THREADS = 5

# --- FinOps Cost Configuration ---
LAMBDA_GB_SEC_COST = 0.0000166667 
MEMORY_MAP = {
    'eco-worker': 0.5,    # 512 MB
    'heavy-worker': 2.0,  # 2048 MB
    'Unknown': 0.125      # Fallback
}

# --- Retry Configuration ---
MAX_RETRIES = 3 
BASE_DELAY = 3 

# --- Multi-Length Payload Samples ---
TEXT_SAMPLES = {
    "Short": "The FinOps framework optimizes costs.",
    "Medium": "The FinOps framework optimizes serverless costs for AI inference. " * 5,
    "Long": "The FinOps framework optimizes serverless costs for AI inference. " * 20,
    "Extra-Long": "The FinOps framework optimizes serverless costs for AI inference. " * 50
}

# AWS Clients
lambda_client = boto3.client('lambda', region_name=REGION)
dynamodb = boto3.resource('dynamodb', region_name=REGION)
table = dynamodb.Table(TABLE_NAME)

csv_data = []
csv_lock = threading.Lock()

def invoke_and_log(function_name, attempt=1):
    size_category = random.choice(list(TEXT_SAMPLES.keys()))
    payload = {"text": TEXT_SAMPLES[size_category]}
    request_id = str(uuid.uuid4())
    
    start_time = time.time()
    try:
        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType='RequestResponse',
            Payload=json.dumps(payload)
        )
        end_time = time.time()
        
        raw_payload = response['Payload'].read().decode('utf-8')
        response_payload = json.loads(raw_payload)
        
        chosen_worker = "Unknown"
        data_to_search = response_payload
        if 'body' in response_payload and isinstance(response_payload['body'], str):
            try:
                data_to_search = json.loads(response_payload['body'])
            except:
                pass
        
        for key in ['worker_response', 'worker_used', 'worker', 'worker_name']:
            if key in data_to_search:
                val = data_to_search[key]
                chosen_worker = val.get('function_name', str(val)) if isinstance(val, dict) else str(val)
                break
        
        if 'eco' in chosen_worker.lower(): final_worker = 'eco-worker'
        elif 'heavy' in chosen_worker.lower(): final_worker = 'heavy-worker'
        else: final_worker = 'Unknown'

        latency = (end_time - start_time) * 1000
        status = response['StatusCode']
        
        # --- COST CALCULATION ---
        memory_gb = MEMORY_MAP.get(final_worker, 0.125)
        cost_usd = (latency / 1000) * memory_gb * LAMBDA_GB_SEC_COST
        readable_time = time.ctime()

        # 1. LOG TO DYNAMODB
        table.put_item(
            Item={
                'RequestId': request_id,
                'Timestamp': str(time.time()),
                'BatchId': 'Final_Test_Benchmark',
                'PayloadSize': size_category,
                'Latency_ms': str(round(latency, 2)),
                'Cost_USD': f"{cost_usd:.10f}",
                'Status': str(status),
                'Retries': attempt - 1
                
            }
        )

        # 2. COLLECT FOR CSV
        with csv_lock:
            csv_data.append([
                function_name, size_category, status, 
                round(latency, 2), f"{cost_usd:.10f}", readable_time, request_id, attempt - 1
            ])

        return f"SUCCESS: {final_worker}"

    except Exception as e:
        if attempt <= MAX_RETRIES:
            wait_time = (BASE_DELAY * (2 ** (attempt - 1))) + random.uniform(0, 1)
            time.sleep(wait_time)
            return invoke_and_log(function_name, attempt + 1)
        else:
            with csv_lock:
                csv_data.append([function_name, size_category, "Failed", 0, "0.00", time.ctime(), request_id, attempt - 1])
            return f"ERROR: {str(e)}"

def run_benchmarks():
    print(f"🚀 Starting Benchmark...")
    target = 'finops-gateway'
    
    with ThreadPoolExecutor(max_workers=CONCURRENT_THREADS) as executor:
        futures = [executor.submit(invoke_and_log, target) for _ in range(TOTAL_REQUESTS_PER_WORKER)]
        for i, f in enumerate(futures):
            f.result()
            if (i + 1) % 50 == 0:
                print(f"   ✅ Progress: {i+1} requests processed.")

    # SAVE TO CSV
    with open(CSV_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Gateway', 'Payload_Size', 'Status', 'Latency_ms', 'Cost_USD', 'Timestamp', 'RequestId', 'RetryCount'])
        writer.writerows(csv_data)

    print(f"\n✅ Load Test Complete. Results saved to {CSV_FILE}")

if __name__ == "__main__":
    run_benchmarks()