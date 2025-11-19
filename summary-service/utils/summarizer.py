import boto3
import json
import os

AWS_REGION = os.getenv("AWS_REGION", "ca-central-1")
MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"

# Initialize Bedrock Runtime client
bedrock = boto3.client("bedrock-runtime", region_name=AWS_REGION)


def generate_summary(text):
    """
    Calls Claude 3 Haiku to summarize medical report text.
    """

    prompt = f"""
    Summarize the following medical report in clear, simple terms
    suitable for a patient to understand:

    --- REPORT START ---
    {text}
    --- REPORT END ---

    Please provide a concise clinical summary.
    """

    # Bedrock request body
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 400,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    response = bedrock.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json"
    )

    response_body = json.loads(response["body"].read())

    # Extract model output
    summary = response_body["content"][0]["text"]

    return summary

