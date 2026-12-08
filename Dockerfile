# Use official AWS Lambda Python image
FROM public.ecr.aws/lambda/python:3.10

# Step 1: Define which model to use
ARG MODEL_ID
ENV MODEL_NAME=${MODEL_ID}

# ---Install build tools needed for sentencepiece ---
RUN yum install -y gcc-c++ cmake make
# ---------------------------------------------------------


# Step 2: Install dependencies with higher timeout for heavy AI libraries
COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip install --default-timeout=1000 --no-cache-dir -r requirements.txt

# Step 3: Copy the script
COPY handler.py .

ARG MODEL_NAME

# Step 4: PRE-DOWNLOAD the model
# Use the AutoModel class to just download the weights without starting a "task"
RUN python -c "from transformers import AutoModel, AutoTokenizer; AutoModel.from_pretrained('${MODEL_NAME}'); AutoTokenizer.from_pretrained('${MODEL_NAME}')"

CMD [ "handler.lambda_handler" ]