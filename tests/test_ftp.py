import importlib.util
import unittest
from pathlib import Path
from ftplib import error_perm


MODULE_PATH = Path(__file__).parents[1] / "sanitize-3.py"
SPEC = importlib.util.spec_from_file_location("sanitize_3_ftp", MODULE_PATH)
sanitize_3 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sanitize_3)


class FakeFTP:
    def __init__(self, failure=None, folder_exists=False):
        self.failure = failure
        self.folder_exists = folder_exists
        self.calls = []

    def connect(self, host, port=21, timeout=None):
        self.calls.append(("connect", host, port, timeout))

    def login(self, user, password):
        self.calls.append(("login", user, password))

    def mkd(self, folder):
        self.calls.append(("mkd", folder))
        if self.failure:
            raise self.failure

    def cwd(self, folder):
        self.calls.append(("cwd", folder))
        if not self.folder_exists:
            raise error_perm("550 Directory unavailable.")

    def quit(self):
        self.calls.append(("quit",))

    def close(self):
        self.calls.append(("close",))


class FtpTests(unittest.TestCase):
    def test_ensure_ftp_folder_logs_in_and_creates_folder(self):
        fake = FakeFTP()
        settings = {"host": "10.30.0.220", "user": "raisecom", "password": "secret"}

        sanitize_3.ensure_ftp_folder(settings, "ring-mpls", ftp_factory=lambda: fake)

        self.assertEqual(fake.calls[0], ("connect", "10.30.0.220", 21, 30))
        self.assertEqual(fake.calls[1], ("login", "raisecom", "secret"))
        self.assertEqual(fake.calls[2], ("mkd", "ring-mpls"))
        self.assertEqual(fake.calls[-1], ("quit",))

    def test_existing_folder_error_is_ignored(self):
        fake = FakeFTP(error_perm("550 Create directory operation failed."), folder_exists=True)
        settings = {"host": "host", "user": "user", "password": "password"}

        sanitize_3.ensure_ftp_folder(settings, "existing", ftp_factory=lambda: fake)

    def test_other_folder_error_is_raised(self):
        fake = FakeFTP(error_perm("550 Permission denied."))
        settings = {"host": "host", "user": "user", "password": "password"}

        with self.assertRaises(sanitize_3.FtpError):
            sanitize_3.ensure_ftp_folder(settings, "forbidden", ftp_factory=lambda: fake)


if __name__ == "__main__":
    unittest.main()
