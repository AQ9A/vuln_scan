"""
Pytest configuration and fixtures
"""
import pytest
import time


@pytest.fixture(scope="session", autouse=True)
def set_current_time():
    """Set current time for test isolation"""
    pytest.current_time = int(time.time())
    yield
    delattr(pytest, 'current_time')

