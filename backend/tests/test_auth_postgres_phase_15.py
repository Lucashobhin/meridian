"""Run separately against a disposable, migrated PostgreSQL database only."""
import os
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select, text, update, func
from sqlalchemy.orm import sessionmaker

from app.modules.auth.models import Role, User
from app.modules.auth.schemas import AdminCreate, UserCreate
from app.modules.auth.service import (
    AccountUnavailable, AdminRequired, EmailAlreadyExists, create_admin, create_user,
)

PASSWORD = 'Test-only-password-123'


@pytest.fixture
def sessions():
    url = os.getenv('MERIDIAN_AUTH_TEST_URL')
    if not url:
        pytest.skip('Set MERIDIAN_AUTH_TEST_URL to the disposable test database')
    engine = create_engine(url, connect_args={'options': '-c statement_timeout=15000'})
    try:
        assert engine.dialect.name == 'postgresql'
        with engine.connect() as conn:
            assert conn.scalar(text('SELECT current_database()')) == 'meridian_auth_test'
        yield sessionmaker(bind=engine, autoflush=False)
    finally:
        engine.dispose()


def new_admin(sessions):
    with sessions() as db:
        return create_admin(db, AdminCreate(full_name='Test Admin',
            email=f'{uuid4().hex}@example.com', password=PASSWORD)).id


def new_data():
    return UserCreate(full_name='Test Manager', email=f'{uuid4().hex}@example.com',
                      password=PASSWORD, role=Role.MANAGER)


def count_email(sessions, email):
    with sessions() as db:
        return db.scalar(select(func.count()).select_from(User).where(User.email == email))


def test_concurrent_duplicate_email(sessions):
    actors = [new_admin(sessions), new_admin(sessions)]
    data = new_data()
    barrier = Barrier(2, timeout=10)

    def worker(actor):
        with sessions() as db:
            barrier.wait()
            try:
                create_user(db, actor, data)
                return 'CREATED'
            except EmailAlreadyExists as exc:
                return str(exc)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, actors))
    assert sorted(results) == ['CREATED', 'EMAIL_ALREADY_EXISTS']
    assert count_email(sessions, data.email) == 1


@pytest.mark.parametrize('change,error', [
    ({'role': Role.MANAGER}, AdminRequired),
    ({'is_active': False}, AccountUnavailable),
])
def test_authorization_change_wins(sessions, change, error):
    actor = new_admin(sessions)
    data = new_data()
    ready = Event()
    worker_pid = []

    def worker():
        with sessions() as db:
            worker_pid.append(db.scalar(text('SELECT pg_backend_pid()')))
            ready.set()
            with pytest.raises(error):
                create_user(db, actor, data)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with sessions() as writer:
            writer.execute(update(User).where(User.id == actor).values(**change))
            writer_pid = writer.scalar(text('SELECT pg_backend_pid()'))
            future = pool.submit(worker)
            try:
                assert ready.wait(5), 'Worker did not start'
                deadline = time.monotonic() + 8
                with sessions() as monitor:
                    while time.monotonic() < deadline:
                        blockers = monitor.scalar(text('SELECT pg_blocking_pids(:pid)'),
                                                  {'pid': worker_pid[0]})
                        if writer_pid in blockers:
                            break
                        time.sleep(0.05)
                    else:
                        pytest.fail('Conditional insert did not wait for the actor row lock')
                writer.commit()
            finally:
                writer.rollback()
            future.result(timeout=20)
    assert count_email(sessions, data.email) == 0
