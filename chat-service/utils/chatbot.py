import boto3
import os
import json

AWS_REGION = os.getenv("AWS_REGION", "ca-central-1")
MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"

# Initialize Bedrock Runtime client
bedrock = boto3.client("bedrock-runtime", region_name=AWS_REGION)


def ask_bedrock(question):
    """
    Sends a conversational question to Claude 3 Haiku.
    """

    prompt = f"""
    You are a helpful medical assistant.
    Provide clear, medically accurate answers.

    Question:
    {question}
    """

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 300,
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

    return response_body["content"][0]["text"]

