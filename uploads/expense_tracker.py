import json
import os
from datetime import datetime
import matplotlib.pyplot as plt

FILENAME = "expenses.json"

# Load existing data
def load_expenses():
    if not os.path.exists(FILENAME):
        return []
    with open(FILENAME, "r") as f:
        return json.load(f)

# Save updated data
def save_expenses(expenses):
    with open(FILENAME, "w") as f:
        json.dump(expenses, f, indent=4)

# Add a new expense
def add_expense(expenses):
    try:
        amount = float(input("Enter amount: ₹"))
        category = input("Enter category (e.g., Food, Transport, etc.): ")
        date_str = input("Enter date (YYYY-MM-DD) or leave blank for today: ")
        date = date_str if date_str else datetime.today().strftime('%Y-%m-%d')

        expense = {"amount": amount, "category": category, "date": date}
        expenses.append(expense)
        save_expenses(expenses)
        print("✅ Expense added successfully.")
    except ValueError:
        print("❌ Invalid amount entered. Please try again.")

# Show summary by category or total
def view_summary(expenses):
    if not expenses:
        print("No expenses recorded yet.")
        return

    print("\n1. Total overall spending")
    print("2. Total spending by category")
    print("3. Monthly summary")
    print("4. Show Graph (optional)")
    choice = input("Choose an option: ")

    if choice == "1":
        total = sum(e["amount"] for e in expenses)
        print(f"\nTotal spending: ₹{total:.2f}")

    elif choice == "2":
        category = input("Enter category to view: ")
        total = sum(e["amount"] for e in expenses if e["category"].lower() == category.lower())
        print(f"Total spent on {category}: ₹{total:.2f}")

    elif choice == "3":
        summary = {}
        for e in expenses:
            month = e["date"][:7]  # 'YYYY-MM'
            summary[month] = summary.get(month, 0) + e["amount"]
        print("\nMonthly Summary:")
        for month, total in sorted(summary.items()):
            print(f"{month}: ₹{total:.2f}")

    elif choice == "4":
        show_graph(expenses)

    else:
        print("❌ Invalid option.")

# Optional: Visual graph
def show_graph(expenses):
    if not expenses:
        print("No data to show.")
        return

    summary = {}
    for e in expenses:
        month = e["date"][:7]
        summary[month] = summary.get(month, 0) + e["amount"]

    months = sorted(summary)
    totals = [summary[m] for m in months]

    plt.figure(figsize=(8,5))
    plt.bar(months, totals, color='skyblue')
    plt.title("Monthly Expense Summary")
    plt.xlabel("Month")
    plt.ylabel("Total Spent (₹)")
    plt.grid(axis='y')
    plt.tight_layout()
    plt.show()

# Edit or delete expense
def edit_or_delete(expenses):
    if not expenses:
        print("No records found.")
        return

    print("\nExpenses:")
    for i, e in enumerate(expenses):
        print(f"{i+1}. ₹{e['amount']} - {e['category']} - {e['date']}")

    try:
        idx = int(input("\nEnter the number to edit/delete: ")) - 1
        if idx < 0 or idx >= len(expenses):
            print("Invalid selection.")
            return

        print("\n1. Edit")
        print("2. Delete")
        choice = input("Choose an option: ")

        if choice == "1":
            new_amount = float(input("New amount (₹): "))
            new_cat = input("New category: ")
            new_date = input("New date (YYYY-MM-DD): ")
            expenses[idx] = {
                "amount": new_amount,
                "category": new_cat,
                "date": new_date
            }
            save_expenses(expenses)
            print("✅ Expense updated.")
        elif choice == "2":
            del expenses[idx]
            save_expenses(expenses)
            print("✅ Expense deleted.")
        else:
            print("❌ Invalid option.")
    except ValueError:
        print("❌ Please enter a valid number.")

# Main menu
def main():
    expenses = load_expenses()
    while True:
        print("\n====== Personal Expense Tracker ======")
        print("1. Add Expense")
        print("2. View Summary")
        print("3. Edit/Delete Expense")
        print("4. Exit")
        choice = input("Enter your choice: ")

        if choice == "1":
            add_expense(expenses)
        elif choice == "2":
            view_summary(expenses)
        elif choice == "3":
            edit_or_delete(expenses)
        elif choice == "4":
            print("Thank you for using Expense Tracker!")
            break
        else:
            print("❌ Invalid choice. Please try again.")

if __name__== "__main__":
    main()