import json
import os
import boto3
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])
USER_ID = os.environ.get("DEMO_USER_ID", "demo-user-088")


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def get_expense_id(event):
    params = event.get("pathParameters") or {}

    # 1. Try common parameter names
    for key in ("expenseId", "id", "expense_id", "expenseID"):
        if params.get(key):
            return params[key]

    # 2. If there is exactly one path parameter, use it whatever it's called
    if len(params) == 1:
        return list(params.values())[0]

    # 3. Last resort: read the ID from the URL itself
    path = event.get("rawPath") or event.get("path") or ""
    parts = [p for p in path.split("/") if p]
    if len(parts) >= 2 and parts[-2] == "expenses":
        return parts[-1]

    return None


def lambda_handler(event, context):
    expense_id = get_expense_id(event)
    if not expense_id:
        print("EVENT RECEIVED:", json.dumps(event))
        return response(400, {
            "error": "expenseId path parameter is required.",
            "debug_path": event.get("rawPath"),
            "debug_params": event.get("pathParameters"),
        })
    try:
        table.delete_item(
            Key={"userId": USER_ID, "expenseId": expense_id},
            ConditionExpression="attribute_exists(userId) AND attribute_exists(expenseId)",
        )
        return response(200, {"message": "Expense deleted successfully."})
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return response(404, {"error": "Expense not found."})
        print("DynamoDB error while deleting expense:", exc)
        return response(500, {"error": "Internal server error."})
    except Exception as exc:
        print("Unexpected error while deleting expense:", repr(exc))
        return response(500, {"error": "Internal server error."})