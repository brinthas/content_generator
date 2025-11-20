import json
import os
import time
import logging
import boto3
from datetime import datetime

# =====================================================
# LOGGING CONFIGURATION
# =====================================================
# Sets up basic logging for the entire Lambda function
# Logs will appear in CloudWatch with INFO level and above
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =====================================================
# AWS BEDROCK CONFIGURATION
# =====================================================
# Model ID and region are expected to be provided via environment variables
# MODEL_ID example: "meta.llama3-70b-instruct-v1:0" or "anthropic.claude-3-haiku..."
MODEL_ID = os.getenv("MODEL_ID")
BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-east-1")

# Initialize the Bedrock Runtime client (used for invoking LLMs)
try:
    bedrock = boto3.client("bedrock-runtime", region_name=BEDROCK_REGION)
except Exception as e:
    logger.error(f"Failed to initialize AWS Bedrock client: {e}")
    bedrock = None


# =====================================================
# TEXT GENERATION FUNCTION
# =====================================================
def generate_description(prompt: str, additionals: str = "") -> str:
    """
    Calls Amazon Bedrock to generate text based on a user prompt.
    
    Args:
        prompt (str): The main user instruction or task
        additionals (str, optional): Extra context or instructions to append
    
    Returns:
        str: Generated text from the model, or error message if failed
    """
    if not bedrock:
        logger.error("Bedrock client not initialized.")
        return "Generation unavailable."

    # Combine main prompt with any additional instructions
    full_prompt = f"{prompt} {additionals}".strip()

    # Request payload – adjust parameters based on the specific model being used
    body = json.dumps({
        "prompt": full_prompt,
        "max_gen_len": 800,      # Maximum tokens to generate (Llama-style models)
        "top_p": 0.9,            # Nucleus sampling
        "temperature": 0.7      # Controls randomness/creativity
    })

    try:
        # Invoke the Bedrock model synchronously
        resp = bedrock.invoke_model(
            modelId=MODEL_ID,
            body=body,
            contentType="application/json",
            accept="application/json"
        )

        # Parse the streaming or direct response body
        output = json.loads(resp["body"].read())
        
        # Different models return the result under different keys
        # (e.g., Llama uses "generation", Mistral may use "outputs"[0]["text"])
        return (output.get("generation") or output.get("output") or "").strip()

    except Exception as e:
        logger.error(f"Bedrock API error: {e}")
        return "AI generation failed."


# =====================================================
# JSON RESPONSE HELPER
# =====================================================
def json_response(code: int, body: dict):
    """
    Standardizes HTTP responses for API Gateway (HTTP API or REST API).
    
    Args:
        code (int): HTTP status code
        body (dict): Python dict that will be serialized to JSON
    
    Returns:
        dict: Properly formatted Lambda proxy response
    """
    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "application/json",
            # Allows requests from any origin (adjust in production for security)
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body)
    }


# =====================================================
# MAIN LAMBDA HANDLER
# =====================================================
def lambda_handler(event, context=None):
    """
    Entry point for AWS Lambda execution.
    Handles incoming API Gateway events and routes them appropriately.
    """
    start = time.time()  # Track execution time for performance monitoring

    # Extract HTTP method and path from the API Gateway event
    path = event.get("path", "")
    method = (event.get("httpMethod") or "").upper()

    try:
        # -------------------------------------------------
        # ENDPOINT: POST /process_prompt
        # Purpose: Receive a prompt and return AI-generated text
        # -------------------------------------------------
        if path.endswith("/process_prompt") and method == "POST":
            # Parse JSON body sent by the client
            body = json.loads(event.get("body") or "{}")

            prompt = body.get("prompt", "")
            additionals = body.get("additionals", "")

            # Generate the description using Bedrock
            output = generate_description(prompt, additionals)

            # Successful response with generated text and execution time
            return json_response(200, {
                "output": output,
                "execution_time": round(time.time() - start, 2)
            })

        # -------------------------------------------------
        # CORS Preflight Handling
        # Required for browser clients making cross-origin requests
        # -------------------------------------------------
        if method == "OPTIONS":
            return json_response(200, {"message": "CORS OK"})

        # -------------------------------------------------
        # Default: Route not found
        # -------------------------------------------------
        return json_response(404, {"message": "Not found"})

    except json.JSONDecodeError as e:
        # Client sent invalid JSON
        logger.warning(f"Invalid JSON in request body: {e}")
        return json_response(400, {"message": "Invalid JSON payload"})

    except Exception as e:
        # Catch-all for unexpected errors – ensures Lambda never crashes silently
        logger.error(f"Unhandled error: {e}", exc_info=True)
        return json_response(500, {"message": "Internal error"})