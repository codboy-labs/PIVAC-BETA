import unittest

from pivac.modules.community.resources import validate_web_link


class CommunityLinkTests(unittest.TestCase):
    def test_accepts_https_link_and_normalizes_title(self):
        self.assertEqual(
            validate_web_link("  Quest guide  ", " https://example.org/quest "),
            ("Quest guide", "https://example.org/quest"),
        )

    def test_rejects_non_web_schemes_and_embedded_credentials(self):
        for url in (
            "javascript:alert(1)",
            "file:///C:/Windows/win.ini",
            "https://user:password@example.org/",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_web_link("unsafe", url)

    def test_rejects_empty_and_excessively_long_titles(self):
        with self.assertRaises(ValueError):
            validate_web_link(" ", "https://example.org")
        with self.assertRaises(ValueError):
            validate_web_link("x" * 81, "https://example.org")


if __name__ == "__main__":
    unittest.main()
