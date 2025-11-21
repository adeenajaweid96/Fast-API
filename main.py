from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Dict, Annotated

app = FastAPI()

# In-memory database for users and their balances
# In a real application, you would use a proper database.
fake_users_db: Dict[str, Dict] = {
    "adeena": {"pin_number": "1234", "bank_balance": 1000},
    "ali": {"pin_number": "5678", "bank_balance": 50000},
    "charlie": {"pin_number": "9876", "bank_balance": 2000},
}

class UserAuth(BaseModel):
    name: str
    pin_number: str

class DepositRequest(BaseModel):
    amount: float

class TransferRequest(BaseModel):
    recipients_name: str
    amount: float

# --- Authentication ---
def get_current_user(name: str) -> Dict:
    """Gets user from the database."""
    if name not in fake_users_db:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    return fake_users_db[name]

async def get_current_user_from_header(x_user_name: Annotated[str, Header()]) -> Dict:
    """Dependency to get user from 'X-User-Name' header."""
    return get_current_user(x_user_name)


@app.post("/authenticate")
async def authenticate(user_auth: UserAuth):
    """
    Authenticates a user and returns their balance.
    This endpoint does not provide a token.
    For subsequent authenticated requests, include the 'X-User-Name' header.
    """
    user = fake_users_db.get(user_auth.name)
    if not user or user["pin_number"] != user_auth.pin_number:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"message": f"Authentication successful. Welcome {user_auth.name}!"}

@app.get("/bank_balance/{name}")
async def get_bank_balance(name: str):
    user = get_current_user(name)
    return {"name": name, "bank_balance": user["bank_balance"]}

@app.post("/deposit")
async def deposit(deposit_request: DepositRequest, current_user: Dict = Depends(get_current_user_from_header)):
    current_user["bank_balance"] += deposit_request.amount
    return {"message": f"Deposit successful. Your new balance is {current_user['bank_balance']}"}

@app.post("/bank-transfer")
async def bank_transfer(transfer_request: TransferRequest, current_user: Dict = Depends(get_current_user_from_header)):
    if transfer_request.amount > current_user["bank_balance"]:
        raise HTTPException(status_code=400, detail="Insufficient funds")

    recipient = fake_users_db.get(transfer_request.recipients_name)
    if not recipient:
        raise HTTPException(status_code=404, detail=f"Recipient '{transfer_request.recipients_name}' not found")

    current_user["bank_balance"] -= transfer_request.amount
    recipient["bank_balance"] += transfer_request.amount

    sender_name = next(name for name, data in fake_users_db.items() if data == current_user)

    return {
        "message": f"Transfer successful. You sent {transfer_request.amount} to {transfer_request.recipients_name}.",
        "sender": {
            "name": sender_name,
            "new_balance": current_user['bank_balance']
        },
        "recipient": {
            "name": transfer_request.recipients_name,
            "new_balance": recipient['bank_balance']
        }
    }


