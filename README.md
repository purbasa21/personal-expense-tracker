# Personal Expense Tracker
Internship project: a small expense tracker built with AWS serverless services (DynamoDB, Lambda, API Gateway, S3).
You can add an expense, see all your expenses, edit one, or delete one. There is also a chart page and a CSV export.

Live site: http://rupee-ledger-team7-2026.s3-website.ap-south-1.amazonaws.com

## How it works
```mermaid
flowchart LR
    A[Browser] --> B[S3 website]
    B --> C[API Gateway]
    C --> D[Lambda functions]
    D --> E[(DynamoDB)]
```
The website is a single HTML file hosted on S3. The charts are drawn inside the page itself with HTML and CSS, so we did not use QuickSight. It sends requests to API Gateway. API Gateway runs the matching Lambda function (written in Python), and the Lambda reads or writes the DynamoDB table.

## API

| Method | Path | Does |
|---|---|---|
| POST | /expenses | add an expense |
| GET | /expenses | list expenses |
| PUT | /expenses/{id} | update an expense |
| DELETE | /expenses/{id} | delete an expense |

Example body for POST and PUT:

```json
{
  "title": "Lunch",
  "amount": 250,
  "category": "Food",
  "expenseDate": "2026-12-06",
  "notes": "optional"
}
```

## Database

Table name: `Expense-Tracker`

- Partition key: `userId`
- Sort key: `expenseId`
- Other fields: title, category, expenseDate, notes, amountPaise, createdAt, updatedAt

We store the amount in paise (250.00 rupees is saved as 25000) so we never have to deal with decimal rounding in DynamoDB.

Right now the app has no login, so every request uses one fixed user id, demo-user-088. It is set in the Lambda environment variable `DEMO_USER_ID`.

## Folders

```
frontend/    index.html (the website)
lambdas/     one Python file per function
.github/workflows/deploy.yml
```

## Deployment

```mermaid
flowchart LR
    A[git push to main] --> B[GitHub Actions]
    B --> C[copy frontend to S3]
    C --> D[site is updated]
```

When we push to `main`, a GitHub Actions workflow copies the `frontend` folder to the S3 bucket. The AWS keys are kept in GitHub secrets, not in the code.

The Lambda functions were created and updated in the AWS console. The code in `lambdas/` is a copy for reference.

## What we learned

- CRUD operations through an API
- Designing a NoSQL table with a partition key and sort key
- Connecting API Gateway, Lambda and DynamoDB
- Debugging with CloudWatch logs and Postman
- Using Git branches and GitHub Actions

## Team

| Name | Work |
|---|---|
| | GitHub, AWS setup |
| | DynamoDB |
| | Lambda (Add - POST) |
| | Lambda (Get - GET) |
| | Lambda (Update - PUT) |
| | Lambda (Delete - DELETE) |
| | Lambda (Summary - GET) |
| | API Gateway (Routes & Integrations) |
| | Frontend (HTML, CSS, JavaScript) |
| | S3 (Website Hosting) |
| | Testing, Debugging & Documentation |

## Possible Improvements
- Login with Amazon Cognito so each person sees only their own expenses.
- Monthly email summary.
- AWS QuickSight dashboard for expense visualization..
_____
