"""Tests for URL utilities."""

import pytest
from utils.url_utils import validate_url, is_same_domain, normalize_url, clean_url


class TestValidateURL:
    def test_valid_https_url(self):
        assert validate_url("https://example.com") == True

    def test_valid_http_url(self):
        assert validate_url("http://example.com") == True

    def test_valid_url_with_path(self):
        assert validate_url("https://example.com/docs/api") == True

    def test_invalid_scheme(self):
        assert validate_url("ftp://example.com") == False

    def test_empty_url(self):
        assert validate_url("") == False

    def test_localhost_blocked(self):
        assert validate_url("http://localhost:8000") == False

    def test_private_ip_blocked(self):
        assert validate_url("http://192.168.1.1") == False
        assert validate_url("http://10.0.0.1") == False
        assert validate_url("http://172.16.0.1") == False

    def test_loopback_blocked(self):
        assert validate_url("http://127.0.0.1") == False

    def test_url_with_query(self):
        assert validate_url("https://example.com/page?q=test") == True


class TestNormalizeURL:
    def test_remove_trailing_slash(self):
        assert normalize_url("https://example.com/") == "https://example.com"
        assert normalize_url("https://example.com/docs/") == "https://example.com/docs"

    def test_remove_fragment(self):
        assert normalize_url("https://example.com/page#section") == "https://example.com/page"


class TestIsSameDomain:
    def test_same_domain(self):
        assert is_same_domain("https://example.com/page1", "https://example.com/page2") == True

    def test_different_domain(self):
        assert is_same_domain("https://other.com/page", "https://example.com/page") == False

    def test_subdomain_different(self):
        assert is_same_domain("https://sub.example.com/page", "https://example.com/page") == False


class TestCleanURL:
    def test_remove_tracking_params(self):
        url = "https://example.com/page?utm_source=twitter&id=123"
        assert "utm_source" not in clean_url(url)

    def test_keep_non_tracking_params(self):
        url = "https://example.com/page?id=123&name=test"
        cleaned = clean_url(url)
        assert "id=123" in cleaned
        assert "name=test" in cleaned
