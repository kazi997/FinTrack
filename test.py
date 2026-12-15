"""
FinTrack — Personal Budget & Expense Tracker
CMPSC 131 Final Project

Reads transaction files without the csv module.
"""

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class Transaction:
    """Represents a single financial transaction."""

    def __init__(self, date: str, description: str, category: str, amount: float):
        self.date = date
        self.description = description
        self.category = category
        self.amount = amount

    def to_line(self) -> str:
        """Return this transaction in the data-file format."""
        return f"{self.date},{self.description},{self.category},{self.amount:.2f}"

    def __str__(self) -> str:
        """Return a readable one-line summary."""
        if self.amount < 0:
            amount_text = f"-${abs(self.amount):,.2f}"
        else:
            amount_text = f"${self.amount:,.2f}"

        return (
            f"{self.date:<10} | {self.description:<25} | "
            f"{self.category:<15} | {amount_text}"
        )


class BudgetTracker:
    """Stores transactions and budget limits and performs analysis."""

    def __init__(self):
        self.transactions = []
        self.budget_limits = {}

    # ---------- Loading data ----------

    def load_from_file(self, filename: str) -> None:
        """Read comma-separated transactions from a file."""
        with open(filename, "r") as file:
            for line in file:
                line = line.strip()
                if line != "":
                    parts = line.split(",")
                    date = parts[0]
                    description = parts[1]
                    category = parts[2]
                    amount = float(parts[3])
                    self.add_transaction(date, description, category, amount)

    def add_transaction(self, date: str, description: str,
                        category: str, amount: float) -> None:
        """Create and store a transaction."""
        transaction = Transaction(date, description, category, amount)
        self.transactions.append(transaction)

    # ---------- Category summary ----------

    def category_totals(self) -> dict:
        """Return each category's net total; expenses are negative."""
        totals = {}
        for transaction in self.transactions:
            category = transaction.category
            if category not in totals:
                totals[category] = 0.0
            totals[category] = totals[category] + transaction.amount
        return totals

    def set_budget_limit(self, category: str, limit: float) -> None:
        """Set or update the monthly budget limit for a category."""
        self.budget_limits[category] = limit

    def print_category_summary(self) -> None:
        """Print category totals and mark categories over budget."""
        totals = self.category_totals()
        print("\nCategory Summary")

        if len(totals) == 0:
            print("No transactions to summarize.")
            return

        for category in totals:
            total = totals[category]
            if total < 0:
                print(f"{category}: spent ${abs(total):,.2f}")
            else:
                print(f"{category}: net positive ${total:,.2f}")

            if category in self.budget_limits:
                spending = -total
                limit = self.budget_limits[category]
                if spending > limit:
                    print(f"  *** OVER BUDGET: ${spending:,.2f} spent, "
                          f"${limit:,.2f} limit ***")
                else:
                    print(f"  Budget: ${spending:,.2f} spent, "
                          f"${limit:,.2f} limit")

    # ---------- Monthly matrix ----------

    def build_monthly_matrix(self) -> tuple:
        """Return sorted categories and their 12-month totals matrix."""
        categories = []
        for transaction in self.transactions:
            if transaction.category not in categories:
                categories.append(transaction.category)
        categories.sort()

        matrix = []
        for i in range(len(categories)):
            row = []
            for j in range(12):
                row.append(0.0)
            matrix.append(row)

        for transaction in self.transactions:
            date_parts = transaction.date.split("/")
            month_text = date_parts[0]
            month = int(month_text)
            j = month - 1

            for i in range(len(categories)):
                if categories[i] == transaction.category:
                    matrix[i][j] = matrix[i][j] + transaction.amount

        return categories, matrix

    def print_monthly_matrix(self) -> None:
        """Print the monthly matrix as an aligned table."""
        categories, matrix = self.build_monthly_matrix()
        print("\nMonthly totals in dollars")
        print(f"{'Category':<18}", end="")
        for m in MONTHS:
            print(f"{m:>12}", end="")
        print()

        for row in range(len(categories)):
            print(f"{categories[row]:<18}", end="")
            for amount in matrix[row]:
                print(f"${amount:>10,.2f}", end="")
            print()

    # ---------- Two-pointer refund matching ----------

    def find_refund_matches(self) -> list:
        """Find transaction pairs whose amounts add to approximately zero."""
        def get_amount(transaction):
            return transaction.amount

        transactions = self.transactions.copy()
        transactions.sort(key=get_amount)

        matches = []
        left = 0
        right = len(transactions) - 1

        while left < right:
            total = transactions[left].amount + transactions[right].amount

            if abs(total) <= 0.01:
                matches.append((transactions[left], transactions[right]))
                left = left + 1
                right = right - 1
            elif total < 0:
                left = left + 1
            else:
                right = right - 1

        return matches

    # ---------- Recursive binary search by date ----------

    def find_transactions_by_date(self, target_date: str) -> list:
        """Recursively search for all transactions on a date."""
        def dates(date_text):
            date_parts = date_text.split("/")
            month = date_parts[0]
            day = date_parts[1]
            year = date_parts[2]
            return year + month + day

        def transaction_date_key(transaction):
            return dates(transaction.date)

        transactions = self.transactions.copy()
        transactions.sort(key=transaction_date_key)
        target = dates(target_date)

        def binary_search(low, high):
            if low > high:
                return -1

            middle = (low + high) // 2
            m = dates(transactions[middle].date)

            if m == target:
                return middle
            if target < m:
                return binary_search(low, middle - 1)
            return binary_search(middle + 1, high)

        found_index = binary_search(0, len(transactions) - 1)
        if found_index == -1:
            return []

        matches = [transactions[found_index]]

        left = found_index - 1
        while left >= 0 and transactions[left].date == target_date:
            matches.insert(0, transactions[left])
            left = left - 1

        right = found_index + 1
        while right < len(transactions) and transactions[right].date == target_date:
            matches.append(transactions[right])
            right = right + 1

        return matches

    # ---------- Export, save, and load ----------

    def export_report(self, filename: str) -> None:
        """Write the category summary and monthly matrix to a text file."""
        totals = self.category_totals()
        categories, matrix = self.build_monthly_matrix()

        with open(filename, "w") as report:
            report.write("FinTrack Report\n\n")
            report.write("Category Summary\n")
            for category in totals:
                total = totals[category]
                if total < 0:
                    report.write(f"{category}: spent ${abs(total):,.2f}\n")
                else:
                    report.write(f"{category}: net positive ${total:,.2f}\n")

                if category in self.budget_limits:
                    spending = -total
                    limit = self.budget_limits[category]
                    if spending > limit:
                        report.write(f"  *** OVER BUDGET: ${spending:,.2f} spent, "
                                     f"${limit:,.2f} limit ***\n")
                    else:
                        report.write(f"  Budget: ${spending:,.2f} spent, "
                                     f"${limit:,.2f} limit\n")

            report.write("\nMonthly totals in dollars\n")
            report.write(f"{'Category':<18}")
            for month in MONTHS:
                report.write(f"{month:>12}")
            report.write("\n")

            for row_index in range(len(categories)):
                report.write(f"{categories[row_index]:<18}")
                for amount in matrix[row_index]:
                    report.write(f"${amount:>10,.2f}")
                report.write("\n")

    def save_session(self, filename: str) -> None:
        """Write transactions and budgets to a plain-text save file."""
        with open(filename, "w") as save_file:
            save_file.write("TRANSACTIONS\n")
            for transaction in self.transactions:
                save_file.write(transaction.to_line() + "\n")
            save_file.write("BUDGETS\n")
            for category in self.budget_limits:
                save_file.write(
                    f"{category},{self.budget_limits[category]}\n"
                )

    def load_session(self, filename: str) -> None:
        """Restore transactions and budgets from a session save file."""
        self.transactions = []
        self.budget_limits = {}
        reading_transactions = False
        reading_budgets = False

        with open(filename, "r") as save_file:
            for line in save_file:
                line = line.strip()
                if line == "TRANSACTIONS":
                    reading_transactions = True
                    reading_budgets = False
                elif line == "BUDGETS":
                    reading_transactions = False
                    reading_budgets = True
                elif line != "":
                    parts = line.split(",")
                    if reading_transactions:
                        date = parts[0]
                        description = parts[1]
                        category = parts[2]
                        amount = float(parts[3])
                        self.add_transaction(date, description, category, amount)
                    elif reading_budgets:
                        category = parts[0]
                        limit = float(parts[1])
                        self.budget_limits[category] = limit


def get_valid_amount(prompt: str) -> float:
    """Keep prompting until the user enters a valid number."""
    while True:
        amount_text = input(prompt)
        try:
            amount = float(amount_text)
            return amount
        except ValueError:
            print("Please enter a valid number.")


def main() -> None:
    tracker = BudgetTracker()

    while True:
        print("\n===== FinTrack Menu =====")
        print("1. Load transactions from file")
        print("2. View all transactions")
        print("3. Add a new transaction")
        print("4. Category summary")
        print("5. Monthly spending matrix")
        print("6. Set a budget limit")
        print("7. Find refund/purchase matches")
        print("8. Search for a transaction by date")
        print("9. Export report to file")
        print("10. Save session")
        print("11. Load session")
        print("12. Quit")

        choice = input("Choose an option: ")

        if choice == "12":
            print("Goodbye!")
            break
        elif choice == "1":
            filename = input("Enter file name: ")
            try:
                tracker.load_from_file(filename)
                print("Transactions loaded.")
            except FileNotFoundError:
                print("File not found. Check the filename and try again.")
        elif choice == "2":
            if len(tracker.transactions) == 0:
                print("No transactions loaded.")
            else:
                for transaction in tracker.transactions:
                    print(transaction)
        elif choice == "3":
            date = input("Enter the date (MM/DD/YYYY): ")
            description = input("Enter the description: ")
            category = input("Enter the category: ")
            amount = get_valid_amount("Enter the amount: ")
            tracker.add_transaction(date, description, category, amount)
            print("Transaction added.")
        elif choice == "4":
            tracker.print_category_summary()
        elif choice == "5":
            tracker.print_monthly_matrix()
        elif choice == "6":
            category = input("Enter the category: ")
            limit = get_valid_amount("Enter the monthly budget limit: ")
            tracker.set_budget_limit(category, limit)
            print("Budget limit saved.")
        elif choice == "7":
            matches = tracker.find_refund_matches()
            if len(matches) == 0:
                print("No refund/purchase matches found.")
            else:
                for purchase, refund in matches:
                    print("Possible match:")
                    print(purchase)
                    print(refund)
        elif choice == "8":
            target_date = input("Enter the date to search (MM/DD/YYYY): ")
            found = tracker.find_transactions_by_date(target_date)
            if len(found) == 0:
                print("No transactions found for that date.")
            else:
                for transaction in found:
                    print(transaction)
        elif choice == "9":
            filename = input("Enter a filename for the report: ")
            try:
                tracker.export_report(filename)
                print("Report exported.")
            except OSError as error:
                print(f"Could not write the report: {error}")
        elif choice == "10":
            filename = input("Enter a filename for the session save: ")
            try:
                tracker.save_session(filename)
                print("Session saved.")
            except OSError as error:
                print(f"Could not save the session: {error}")
        elif choice == "11":
            filename = input("Enter the session filename to load: ")
            try:
                tracker.load_session(filename)
                print("Session loaded.")
            except FileNotFoundError:
                print("Save file not found. Check the filename and try again.")
        else:
            print("Not a valid option.")


if __name__ == "__main__":
    main()