from django.urls import reverse

from core.testing import APITestBase, make_admin, make_product, make_user


class CoreTests(APITestBase):
    def test_health_check(self):
        res = self.client.get(reverse("health-check"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "ok", "database": "ok"})

    def test_api_docs_available(self):
        self.assertEqual(self.client.get(reverse("schema")).status_code, 200)
        self.assertEqual(self.client.get(reverse("swagger-ui")).status_code, 200)

    def test_error_format_is_consistent(self):
        res = self.client.post(reverse("auth-login"), {})
        self.assertEqual(res.status_code, 400)
        self.assertIn("detail", res.data)
        self.assertIn("errors", res.data)
        res = self.client.get(reverse("auth-profile"))
        self.assertEqual(res.status_code, 401)
        self.assertIn("detail", res.data)

    def test_admin_stats_are_admin_only(self):
        student = make_user()
        make_product(student)
        self.login(student)
        self.assertEqual(self.client.get(reverse("admin-stats")).status_code, 403)
        self.login(make_admin())
        res = self.client.get(reverse("admin-stats"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["total_students"], 1)
        self.assertEqual(res.data["total_listings"], 1)
        self.assertIn("pending", res.data["orders"])

    def test_admin_report_moderation(self):
        seller, reporter = make_user(), make_user("r@bmsce.ac.in")
        product = make_product(seller)
        self.login(reporter)
        self.client.post(reverse("product-report", args=[product.pk]), {"reason": "spam"})
        self.assertEqual(self.client.get(reverse("admin-report-list")).status_code, 403)
        self.login(make_admin())
        reports = self.client.get(reverse("admin-report-list")).data["results"]
        self.assertEqual(len(reports), 1)
        res = self.client.patch(reverse("admin-report-detail", args=[reports[0]["id"]]), {"is_resolved": True})
        self.assertTrue(res.data["is_resolved"])


class SingleServerModeTests(APITestBase):
    """Django can serve the built React app (frontend/dist) so one server runs everything."""

    def test_react_pages_get_index_html_but_api_stays_api(self):
        import tempfile
        from pathlib import Path

        from django.test import override_settings

        with tempfile.TemporaryDirectory() as dist:
            Path(dist, "index.html").write_text("<div id=root></div><!-- campus connect build -->")
            with override_settings(FRONTEND_DIST=Path(dist)):
                for path in ["/", "/marketplace", "/product/3", "/dashboard?tab=orders", "/admin-panel"]:
                    res = self.client.get(path)
                    self.assertEqual(res.status_code, 200, path)
                    self.assertIn(b"campus connect build", res.content)
                self.assertEqual(self.client.get("/api/health/").json()["status"], "ok")
                self.assertEqual(self.client.get("/api/does-not-exist/").status_code, 404)
                self.assertEqual(self.client.get("/admin/").status_code, 302)  # Django admin login

    def test_helpful_page_when_frontend_not_built(self):
        from pathlib import Path

        from django.test import override_settings

        with override_settings(FRONTEND_DIST=Path("/nonexistent/dist")):
            res = self.client.get("/marketplace")
        self.assertEqual(res.status_code, 404)
        self.assertIn(b"npm run build", res.content)
