import unittest
from ai_provider import chat_endpoint,ai_model,settings,NoRedirect
class ProviderTests(unittest.TestCase):
    def test_endpoint_accepts_base_or_full_path(self):
        self.assertEqual(chat_endpoint("https://api.example.com/v1"),
                         "https://api.example.com/v1/chat/completions")
        self.assertEqual(chat_endpoint("https://api.example.com/v1/chat/completions"),
                         "https://api.example.com/v1/chat/completions")
    def test_endpoint_rejects_unsafe(self):
        for url in ("http://api.example.com/v1","https://u:p@api.example.com/v1",
                    "https://api.example.com/v1?key=a","https://api.example.com/v1#frag",
                    "https://api.example.com/a//b","ftp://api.example.com/v1",""):
            with self.subTest(url=url),self.assertRaises(ValueError):
                chat_endpoint(url)
    def test_model_from_repo_variable_only(self):
        self.assertEqual(ai_model("quotum/gpt-4o-mini"),"quotum/gpt-4o-mini")
        for value in ("", "x\nAuthorization: Bearer leak", " "):
            with self.assertRaises(ValueError):ai_model(value)
    def test_env_secret_not_embedded_in_url(self):
        url,model,key=settings({"QUOTUM_API_ENDPOINT":"https://example.org/v1",
             "QUOTUM_API_MODEL":"quotum-model","QUOTUM_API_KEY":"private_key"})
        self.assertNotIn(key,url)
        self.assertEqual(model,"quotum-model")
    def test_missing_config_fails_closed(self):
        for key in ("QUOTUM_API_ENDPOINT","QUOTUM_API_MODEL","QUOTUM_API_KEY"):
            env={"QUOTUM_API_ENDPOINT":"https://example.org/v1",
                 "QUOTUM_API_MODEL":"model-1","QUOTUM_API_KEY":"secret"}
            env.pop(key)
            with self.subTest(key=key),self.assertRaises(ValueError):settings(env)

if __name__=="__main__":unittest.main()
