import time
import os
from transformers import pipeline

# --- 1. CONFIGURATION LAYER ---
# We define the models and the test data at the top so they are easy to change.
HEAVY_MODEL = "sshleifer/distilbart-cnn-12-6"
ECO_MODEL = "huawei-noah/TinyBERT_General_4L_312D"

SAMPLE_TEXT = """
The Birla Institute of Technology & Science (BITS), Pilani is a private deemed university 
in Pilani, India. It focuses primarily on higher education and research in engineering 
and the sciences. My dissertation under them focuses on master serverless architectures and FinOps optimization. 
"""

# --- 2. THE ENGINE (The Function) ---
def test_inference(model_name, label):
    print(f"\n--- Testing {label} Model: {model_name} ---")
    
    start_load = time.time()
    
    # NEW LOGIC: Remove the task strings entirely. 
    # Just pass the model_name. The library will auto-detect the task.
    try:
        pipe = pipeline(model=model_name)
    except Exception as e:
        # Fallback for TinyBERT which might need a hint
        pipe = pipeline(task="text-classification", model=model_name)
    
    load_time = time.time() - start_load
    
    # We need to know what task it chose to handle the result correctly
    current_task = pipe.task
    
    start_inf = time.time()
    
    # Handle the inference based on what the model actually is
    if "summarization" in current_task or "text2text" in current_task or "generation" in current_task:
        result = pipe(SAMPLE_TEXT, max_length=50)
    else:
        result = pipe(SAMPLE_TEXT)
        
    inf_time = time.time() - start_inf
    
    print(f"Model Load Time: {load_time:.2f}s")
    print(f"Inference Time: {inf_time:.2f}s")
    print(f"Result: {result}")
    
    return inf_time

# --- 3. THE ORCHESTRATOR (The Main Block) ---
if __name__ == "__main__":
    print("Starting BITS Pilani Dissertation Benchmark...")
    
    # Execute Heavy Model Test
    heavy_time = test_inference(HEAVY_MODEL, "HEAVY")
    
    # Execute Eco Model Test
    eco_time = test_inference(ECO_MODEL, "ECO")

    # LOGIC E: Final Quantitative Analysis
    if eco_time > 0:
        multiplier = heavy_time / eco_time
        print("\n" + "="*30)
        print(f"FINAL FINDING: The Eco model is {multiplier:.1f}x faster than the Heavy model.")
        print("="*30)