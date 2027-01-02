import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class ClientHunterWebsiteFormTests(unittest.TestCase):
    def test_public_lead_form_has_required_consent_and_contact_fields(self):
        match = re.search(r'<form id="publicLeadForm"[^>]*>(.*?)</form>', HTML, re.S)
        self.assertIsNotNone(match, "public Client Hunter form is missing")
        form = match.group(0)
        for field in ('name="full_name"', 'name="phone"', 'name="city"', 'name="request_details"'):
            self.assertIn(field, form)
        self.assertRegex(form, r'<input name="consent" type="checkbox" required')
        self.assertIn('name="website_url"', form)

    def test_form_posts_to_crm_and_preserves_opt_in_attribution(self):
        self.assertIn("https://maximum-plus-crm.onrender.com/api/public/leads", HTML)
        for key in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"):
            self.assertIn(key, HTML)
        self.assertIn("submission_id:submissionId", HTML)
        self.assertIn("landing_path:window.location.pathname", HTML)
        self.assertIn("consent:values.get('consent')==='on'", HTML)

    def test_honeypot_is_sent_to_server_and_city_is_not_prefilled(self):
        form = re.search(r'<form id="publicLeadForm"[^>]*>(.*?)</form>', HTML, re.S).group(1)
        self.assertIn("website_url:String(values.get('website_url')||'').trim()", HTML)
        self.assertNotIn("if(leadForm.elements.website_url.value)return", HTML)
        self.assertNotRegex(form, r'name="city"[^>]*value=')

    def test_form_does_not_assign_client_controlled_source(self):
        form_script = HTML[HTML.index("const leadForm="):HTML.index("</script>", HTML.index("const leadForm="))]
        self.assertNotRegex(form_script, r"(?<!utm_)\bsource\s*:")
        self.assertIn("method:'POST'", form_script)

    def test_consent_links_to_a_public_privacy_policy(self):
        self.assertIn('href="/privacy-policy.html"', HTML)
        policy = (ROOT / "privacy-policy.html").read_text(encoding="utf-8")
        for phrase in ("Які дані ми отримуємо", "Мета та підстава обробки", "Строк зберігання", "Ваші права"):
            self.assertIn(phrase, policy)
        self.assertIn("12 місяців", policy)


if __name__ == "__main__":
    unittest.main()
