from getpass import getpass

from pydantic import ValidationError

from app.core.database import SessionLocal
from app.modules.auth.schemas import AdminCreate
from app.modules.auth.service import EmailAlreadyExists, create_admin


def main():
    name = input('Full name: ').strip()
    email = input('Email: ').strip()
    password = getpass('Password (minimum 12 characters): ')
    try:
        data = AdminCreate(full_name=name, email=email, password=password)
    except ValidationError:
        print('INVALID_ADMIN_INPUT')
        return 1
    with SessionLocal() as db:
        try:
            user = create_admin(db, data)
        except EmailAlreadyExists:
            print('EMAIL_ALREADY_EXISTS')
            return 1
        print(f'Admin created: {user.email}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
