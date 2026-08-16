import sys
import os

backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend"))
sys.path.insert(0, backend_path)

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

import unittest
from django.test.utils import setup_test_environment, teardown_test_environment
from django.db import connection

setup_test_environment()
old_db_name = connection.creation.create_test_db(verbosity=0)

try:
    from accounts.tests import PasswordlessAuthenticationTests

    suite = unittest.TestLoader().loadTestsFromTestCase(PasswordlessAuthenticationTests)
    with open("test_tracelogs.txt", "w", encoding="utf-8") as f:
        runner = unittest.TextTestRunner(stream=f, verbosity=2)
        result = runner.run(suite)
finally:
    connection.creation.destroy_test_db(old_db_name, verbosity=0)
    teardown_test_environment()
