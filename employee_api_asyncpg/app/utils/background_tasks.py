
from datetime import datetime


def log_employee_creation(
    employee_id: int,
    employee_name: str,
) -> None:
    # Get the current date and time.
    timestamp = datetime.now().isoformat(timespec="seconds")

    # Print the employee creation log in the server terminal.
    print(
        f"[{timestamp}] "
        f"Employee created: ID={employee_id}, "
        f"Name={employee_name}"
    )
