import json
import os
from datetime import datetime, timezone, date
from decimal import Decimal, InvalidOperation
import boto3
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])
USER_ID = os.environ.get("DEMO_USER_ID", "demo-user-088")
ALLOWED_FIELDS = {"title", "amount", "category", "expenseDate", "notes"}


def json_default(obj):
    # DynamoDB returns numbers as Decimal, which json.dumps can't handle
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    raise TypeError(f"Not serializable: {type(obj)}")


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=json_default),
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
    try:
        expense_id = get_expense_id(event)
        if not expense_id:
            print("EVENT RECEIVED:", json.dumps(event))
            return response(400, {
                "error": "expenseId path parameter is required.",
                "debug_path": event.get("rawPath"),
                "debug_params": event.get("pathParameters"),
            })

        body = json.loads(event.get("body") or "{}")
        if not isinstance(body, dict) or not body:
            return response(400, {"error": "Provide at least one field to update."})
        unknown = set(body.keys()) - ALLOWED_FIELDS
        if unknown:
            return response(400, {"error": "Unsupported field(s): " + ", ".join(sorted(unknown))})

        names, values, updates = {}, {}, []

        if "title" in body:
            title = str(body["title"]).strip()
            if not title or len(title) > 100:
                return response(400, {"error": "Title is required (max 100 characters)."})
            names["#title"] = "title"
            values[":title"] = title
            updates.append("#title = :title")

        if "amount" in body:
            try:
                amount = Decimal(str(body["amount"]))
                if not amount.is_finite() or amount <= 0 or amount > Decimal("100000000"):
                    raise InvalidOperation()
                paise = amount * 100
                if paise != paise.to_integral_value():
                    return response(400, {"error": "Amount can have at most 2 decimal places."})
                values[":amount"] = int(paise)
                updates.append("amountPaise = :amount")
            except (InvalidOperation, ValueError):
                return response(400, {"error": "Amount must be a positive number."})

        if "category" in body:
            category = str(body["category"]).strip()
            if not category or len(category) > 40:
                return response(400, {"error": "A valid category is required."})
            values[":category"] = category
            updates.append("category = :category")

        if "expenseDate" in body:
            expense_date = str(body["expenseDate"]).strip()
            try:
                date.fromisoformat(expense_date)
            except ValueError:
                return response(400, {"error": "expenseDate must use YYYY-MM-DD format."})
            values[":date"] = expense_date
            updates.append("expenseDate = :date")

        if "notes" in body:
            notes = str(body["notes"]).strip()
            if len(notes) > 500:
                return response(400, {"error": "Notes must be 500 characters or fewer."})
            values[":notes"] = notes
            updates.append("notes = :notes")

        values[":updated"] = datetime.now(timezone.utc).isoformat()
        updates.append("updatedAt = :updated")
        update_expr = "SET " + ", ".join(updates)

        update_args = {
            "Key": {"userId": USER_ID, "expenseId": expense_id},
            "UpdateExpression": update_expr,
            "ConditionExpression": "attribute_exists(userId) AND attribute_exists(expenseId)",
            "ExpressionAttributeValues": values,
            "ReturnValues": "ALL_NEW",
        }
        if names:
            update_args["ExpressionAttributeNames"] = names

        result = table.update_item(**update_args)
        return response(200, {"message": "Expense updated successfully.", "expense": result["Attributes"]})

    except json.JSONDecodeError:
        return response(400, {"error": "Request body must be valid JSON."})
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return response(404, {"error": "Expense not found."})
        print("DynamoDB error while updating expense:", exc)
        return response(500, {"error": "Internal server error."})
    except Exception as exc:
        print("Unexpected error while updating expense:", repr(exc))
        return response(500, {"error": "Internal server error."})