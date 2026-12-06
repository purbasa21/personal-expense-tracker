import json
import os
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])
USER_ID = os.environ.get("DEMO_USER_ID", "demo-user-001")

def json_default(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError(f"Unsupported type: {type(value)}")

def lambda_handler(event, context):
    try:
        items = []
        query_args = {
            "KeyConditionExpression": Key("userId").eq(USER_ID)
        }
        while True:
            result = table.query(**query_args)
            items.extend(result.get("Items", []))
            last_key = result.get("LastEvaluatedKey")
            if not last_key:
                break
            query_args["ExclusiveStartKey"] = last_key

        items.sort(key=lambda x: (x.get("expenseDate", ""), x.get("createdAt", "")), reverse=True)
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"expenses": items}, default=json_default)
        }
    except Exception:
        print("Unexpected error while retrieving expenses")
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "Internal server error."})
        }