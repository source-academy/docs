import io
import socket
import unittest
from unittest import mock

import scan


def address(ip, port=443):
    if ":" in ip:
        return socket.AF_INET6, socket.SOCK_STREAM, 6, "", (ip, port, 0, 0)
    return socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)


class LinkTransport(unittest.TestCase):
    def test_source_lines_use_exact_rendered_links(self):
        target = "https://docs.example.org/guide"
        readme = "\n".join((
            "<!-- links", target, "-->", "```", target, "```", "`start", target + "`",
            f"[guide]({target}) and <{target}#anchor>", target + "-archive", target))
        self.assertEqual(scan.readme_link_locations(readme), {target: {9, 11}, target + "-archive": {10}})
        self.assertEqual(scan.readme_links("[manual](HTTPS://docs.example.org/guide!)"), ["HTTPS://docs.example.org/guide!"])

    def test_skipped_destinations_make_no_request(self):
        with mock.patch.object(socket, "getaddrinfo") as resolve, mock.patch.object(socket, "socket") as connect:
            for url in ("https://printer.local/", "https://intranet/", "https://name@example.org/",
                        "https://example.org:8443/", "file:///sample"):
                with self.subTest(url=url):
                    self.assertIsNone(scan.http_status(url))
            resolve.assert_not_called()
            connect.assert_not_called()

    def test_non_public_or_mixed_answers_are_skipped_before_connecting(self):
        with mock.patch.object(socket, "getaddrinfo") as resolve, mock.patch.object(socket, "socket") as connect:
            for ips in (["192.0.2.10"], ["2606:4700:4700::1111", "2001:db8::10"], ["ff02::1"]):
                resolve.return_value = [address(ip) for ip in ips]
                self.assertIsNone(scan.http_status("https://docs.example.org/"))
            connect.assert_not_called()

    def test_https_connects_to_checked_address_and_verifies_the_named_host(self):
        target = address("2606:4700:4700::1111")
        with mock.patch.object(socket, "getaddrinfo", return_value=[target]) as resolve, \
             mock.patch.object(socket, "socket") as create, \
             mock.patch.object(scan.ssl, "create_default_context") as context, \
             mock.patch.object(scan.http.client, "HTTPSConnection") as https:
            sock = create.return_value.__enter__.return_value
            connection = https.return_value
            response = connection.getresponse.return_value.__enter__.return_value
            response.status = 200
            self.assertEqual(scan.http_status("https://docs.example.org/guide?x=y#intro"), 200)
            resolve.assert_called_once_with("docs.example.org.", 443, type=socket.SOCK_STREAM)
            sock.connect.assert_called_once_with(target[-1])
            context.return_value.wrap_socket.assert_called_once_with(sock, server_hostname="docs.example.org")
            connection.request.assert_called_once_with("HEAD", "/guide?x=y", headers={"User-Agent": "source-academy-health-scan"})
            response.read.assert_not_called()

    def test_http_sends_only_public_link_headers(self):
        target = address("1.1.1.1", 80)
        with mock.patch.object(socket, "getaddrinfo", return_value=[target]), mock.patch.object(socket, "socket") as create:
            sock = create.return_value.__enter__.return_value
            sock.makefile.return_value = io.BytesIO(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
            with mock.patch.dict("os.environ", {"HTTP_PROXY": "http://proxy.example.org", "READ_TOKEN": "fixture"}):
                self.assertEqual(scan.http_status("http://docs.example.org/page"), 200)
            sock.connect.assert_called_once_with(target[-1])
            request = b"".join(call.args[0] for call in sock.sendall.call_args_list)
            self.assertTrue(request.startswith(b"HEAD /page HTTP/1.1\r\nHost: docs.example.org\r\n"))
            self.assertNotIn(b"Authorization:", request)
            self.assertNotIn(b"fixture", request)

    def test_redirects_recheck_the_destination(self):
        with mock.patch.object(scan, "link_response", side_effect=[(302, "../new"), (307, "https://other.org/"), (200, None)]) as hop:
            self.assertEqual(scan.http_status("https://docs.example.org/old/page"), 200)
            self.assertEqual([call.args[0] for call in hop.call_args_list], [
                "https://docs.example.org/old/page", "https://docs.example.org/new", "https://other.org/"])
        with mock.patch.object(scan, "link_response", return_value=(301, "/cycle")) as hop:
            self.assertIsNone(scan.http_status("https://docs.example.org/cycle"))
            self.assertEqual(hop.call_count, 6)

    def test_refused_head_uses_get_but_uncertain_results_stay_unknown(self):
        with mock.patch.object(scan, "link_response", side_effect=[(405, None), (410, None)]) as hop:
            self.assertEqual(scan.http_status("https://docs.example.org/"), 410)
            self.assertEqual([call.args[1] for call in hop.call_args_list], ["HEAD", "GET"])
        with mock.patch.object(scan, "link_response", return_value=(None, None)) as hop:
            self.assertIsNone(scan.http_status("https://docs.example.org/"))
            hop.assert_called_once()
