import argparse
import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.core.database import SessionLocal
from app.modules.user.exceptions import EmailAlreadyExistsException
from app.modules.user.repository import UserRepository
from app.modules.user.service import UserService


def read_password() -> str:
    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")

    if password != confirmation:
        raise ValueError("Passwords do not match.")

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password cannot exceed 72 bytes.")

    return password


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    arguments = parser.parse_args()

    try:
        email = str(TypeAdapter(EmailStr).validate_python(arguments.email))
        password = read_password()
    except (ValidationError, ValueError) as exception:
        print(f"Error: {exception}", file=sys.stderr)
        raise SystemExit(1)

    db = SessionLocal()
    try:
        service = UserService(UserRepository(db))
        service.create_manager(email, password)
    except EmailAlreadyExistsException as exception:
        print(f"Error: {exception.message}", file=sys.stderr)
        raise SystemExit(1)
    finally:
        db.close()

    print("Manager created successfully.")


if __name__ == "__main__":
    main()
