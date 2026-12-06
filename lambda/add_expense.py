import json
import os
import uuid
from datetime import datetime, timezone, date
from decimal import Decimal, InvalidOperation
import boto3

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])
USER_ID = os.environ.get("DEMO_USER_ID", "demo-user-001")

def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body)
    }

def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body") or "{}")
        title = str(body.get("title", "")).strip()
        category = str(body.get("category", "")).strip()
        expense_date = str(body.get("expenseDate", "")).strip()
        notes = str(body.get("notes", "")).strip()

        if not title or len(title) > 100:
            return response(400, {"error": "Title is required (max 100 characters)."})
        if not category or len(category) > 40:
            return response(400, {"error": "A valid category is required."})
        try:
            amount = Decimal(str(body.get("amount", "")))
            if not amount.is_finite() or amount <= 0 or amount > Decimal("100000000"):
                raise InvalidOperation()
            paise_decimal = amount * 100
            if paise_decimal != paise_decimal.to_integral_value():
                return response(400, {"error": "Amount can have at most 2 decimal places."})
            amount_paise = int(paise_decimal)
        except (InvalidOperation, ValueError):
            return response(400, {"error": "Amount must be a positive number."})

        try:
            date.fromisoformat(expense_date)
        except ValueError:
            return response(400, {"error": "expenseDate must use YYYY-MM-DD format."})

        if len(notes) > 500:
            return response(400, {"error": "Notes must be 500 characters or fewer."})

        now = datetime.now(timezone.utc).isoformat()
        expense_id = str(uuid.uuid4())
        item = {
            "userId": USER_ID,
            "expenseId": expense_id,
            "title": title,
            "amountPaise": amount_paise,
            "category": category,
            "expenseDate": expense_date,
            "notes": notes,
            "createdAt": now,
            "updatedAt": now
        }
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(userId) AND attribute_not_exists(expenseId)")
        return response(201, {"message": "Expense created successfully.", "expense": item})
    except json.JSONDecodeError:
        return response(400, {"error": "Request body must be valid JSON."})
    except Exception:
        print("Unexpected error while creating expense")
        return response(500, {"error": "Internal server error."})