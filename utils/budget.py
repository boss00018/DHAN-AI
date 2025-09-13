def get_budget_plan(data):
    income = data.get('income', 0)
    expenses = data.get('expenses', {})
    essentials = income * 0.5
    savings = income * 0.2
    investments = income * 0.3
    return {
        "income": income,
        "essentials": essentials,
        "savings": savings,
        "investments": investments,
        "advice": "Allocate 50% to essentials, 20% to savings, 30% to investments."
    }

def track_expenses(data):
    # Placeholder for expense tracking
    return {"status": "Expenses tracked", "data": data}
