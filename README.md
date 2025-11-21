## AWS Lambda – Bedrock Text Generation API

This project provides an AWS Lambda function that exposes an HTTP API endpoint for generating text using Amazon Bedrock models.
It is designed to be simple, modular, and production-ready.

### The Lambda exposes:

POST /process_prompt : which takes a prompt and optional context, then returns a generated response.

### Features:
- Serverless API using AWS Lambda + API Gateway
- Supports any Bedrock text-generation model (Llama, Claude, Mistral, etc.)
- Simple HTTP JSON interface
- CORS enabled
- Fully environment-variable driven
- Clean error handling and logging

### Project Structure

| File/Folder            | Description               |
|------------------------|---------------------------|
| `lambda_function.py`   | Main Lambda handler       |
| `requirements.txt`     | Python dependencies       |
| `README.md`            | Project documentation     |


### Environment Variables:

You must configure these in the Lambda console:

| Variable        | Description              | Example                           |
|-----------------|--------------------------|-----------------------------------|
| `MODEL_ID`      | Bedrock model ID         | `meta.llama3-70b-instruct-v1:0`   |
| `BEDROCK_REGION`| AWS Region for Bedrock   | `us-east-1`                       |


### Installation & Deployment:

1. Clone the repository
- `git clone <your-repo-url>`
- `cd <your-repo-name>`

2. Create virtual environment (optional but recommended)
- `python3 -m venv venv`
- `source venv/bin/activate`  # MacOS/Linux
- `venv\Scripts\activate`    # Windows

3. Install dependencies
- `pip install -r requirements.txt`

4. Zip the deployment package

- ### AWS Lambda requires a .zip file containing:

- #### lambda_function.py

    - boto3 and other dependencies (if you are not using Lambda layers)

- #### Create zip:

    - `zip -r deployment.zip lambda_function.py`

- #### If deploying with dependencies:

    - `pip install -r requirements.txt -t .`
    - `zip -r deployment_package.zip .`

5. Deploy to AWS Lambda

#### Choose one:

- ##### Option A — Upload zip manually

    - Go to AWS Lambda console
    - Create function → “Author from scratch”
    - Upload the zip under Code → Upload from → .zip file
    - Set runtime: Python 3.10 or Python 3.12
    - Add environment variables
    - Add an AWS IAM role with Bedrock access (bedrock:InvokeModel)

- ##### Option B — Deploy using AWS CLI
    aws lambda update-function-code \
        --```json function-name <your-function> ```
        --```json zip-file fileb://deployment_package.zip```

### API Usage:

#### POST /process_prompt:

URL example (API Gateway):

https://your-api-id.execute-api.region.amazonaws.com/process_prompt

### Example Request

```json
{
  "prompt": "Explain the concept of serverless computing.",
  "additionals": "Keep it simple."
}
```
#### Sample Output

```json
{
  "output": "<model-generated-text>",
  "execution_time": 1.42
}
```


How it Works

The Lambda:
- Receives event from API Gateway

### Extracts:

- prompt
- additionals
- Calls Bedrock using boto3
- Parses the model output
- Returns structured JSON response

### IAM Permissions Needed

Your Lambda execution role must include the following permission:

```json
{
  "Effect": "Allow",
  "Action": [
    "bedrock:InvokeModel"
  ],
  "Resource": "*"
}
```

### Local Testing

You can mock an event:

```python
from lambda_function import lambda_handler

event = {
    "path": "/process_prompt",
    "httpMethod": "POST",
    "body": '{"prompt":"Hello", "additionals":""}'
}

print(lambda_handler(event))
```

### License:

MIT License or your preferred license.
