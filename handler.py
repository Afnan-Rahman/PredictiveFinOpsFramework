import os
import time
from transformers import pipeline

# Get model name from environment
MODEL_NAME = os.getenv("MODEL_NAME", "sshleifer/distilbart-cnn-12-6")

print(f"BOOTING: Loading {MODEL_NAME}...")

# The library will auto-detect the task from the model's metadata.
try:
    pipe = pipeline(model=MODEL_NAME)
    print(f"Successfully loaded task: {pipe.task}")
except Exception as e:
    print(f"Auto-load failed, trying manual fallback: {e}")
    # Fallback only if auto-load fails
    task = "text-classification" if "tinybert" in MODEL_NAME.lower() else "text-generation"
    pipe = pipeline(task=task, model=MODEL_NAME)
# -------------------------------------

def lambda_handler(event, context):
    input_text = event.get("text", "Default BITS test")
    
    start_time = time.time()
    
    # Run Inference
    # The pipeline handles text2text vs classification results differently
    if "generation" in pipe.task or "summarization" in pipe.task:
        result = pipe(input_text, max_length=50)
    else:
        result = pipe(input_text)
        
    end_time = time.time()
    
    return {
        "statusCode": 200,
        "body": {
            "result": result,
            "latency_ms": (end_time - start_time) * 1000,
            "model_used": MODEL_NAME
        }
    }