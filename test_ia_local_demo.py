import json
import unittest
from unittest.mock import patch,MagicMock
import ia_local_demo as ia

NAME="qwen2.5:3b"
DIGEST="a"*64
def model():
    return {"name":NAME,"model":NAME,"digest":DIGEST,"details":{"format":"gguf"}}
def catalog():return {"models":[model()]}
def response():return {"model":NAME,"done":True,"done_reason":"stop","response":"Propuesta ficticia para revisión."}

class LocalAITests(unittest.TestCase):
    def test_closed_inputs(self):
        for args in (("texto privado","resumir",NAME,DIGEST),("consignas","texto libre",NAME,DIGEST),("consignas","resumir","modelo-cloud",DIGEST)):
            with patch.object(ia,"_http") as http:
                with self.assertRaises(ValueError):ia.generate(*args,confirmed=True)
                http.assert_not_called()
    def test_consent_required(self):
        with patch.object(ia,"_http") as http:
            with self.assertRaises(ValueError):ia.generate("consignas","resumir",NAME,DIGEST)
            http.assert_not_called()
    def test_catalog_filters(self):
        models=[model(),model()|{"name":"qwen3:cloud"},model()|{"name":"llama3.2:1b","model":"llama3.2:1b","remote_host":"external"},model()|{"name":"gemma3:1b","model":"gemma3:1b","details":{"format":"cloud"}},model()|{"name":"gemma3:4b","model":"gemma3:4b","digest":"bad"}]
        with patch.object(ia,"_http",return_value={"models":models}):
            self.assertEqual(ia.installed(),{NAME:DIGEST})
    def test_missing_model_never_generates(self):
        with patch.object(ia,"_http",return_value={"models":[]}) as http:
            with self.assertRaises(ValueError):ia.generate("consignas","resumir",NAME,DIGEST,confirmed=True)
            http.assert_called_once_with("/api/tags")
    def test_changed_digest_rejected(self):
        with patch.object(ia,"_http",side_effect=[catalog(),response(),{"models":[model()|{"digest":"b"*64}]}]):
            with self.assertRaises(ValueError):ia.generate("consignas","resumir",NAME,DIGEST,confirmed=True)
    def test_only_synthetic_payload(self):
        with patch.object(ia,"_http",side_effect=[catalog(),response(),catalog()]) as http:
            result=ia.generate("consignas","resumir",NAME,DIGEST,confirmed=True)
            path,body=http.call_args_list[1].args
            self.assertEqual(path,"/api/generate")
            self.assertEqual(body["prompt"],ia.OPERATIONS["resumir"]+"\nTexto de demostración:\n"+ia.SAMPLES["consignas"][1])
            self.assertEqual(body["keep_alive"],0)
            self.assertFalse(body["stream"])
            self.assertEqual(result["propuesta"],response()["response"])
            self.assertNotIn("Z00Z00001Z",json.dumps(body))
    def test_unfinished_or_unexpected_model(self):
        for bad in (response()|{"done":False},response()|{"done_reason":"length"},response()|{"model":"otro"},response()|{"response":""}):
            with patch.object(ia,"_http",side_effect=[catalog(),bad]):
                with self.assertRaises(ValueError):ia.generate("consignas","resumir",NAME,DIGEST,confirmed=True)
    def test_loopback_and_redirect(self):
        with patch("ia_local_demo.http.client.HTTPConnection") as factory:
            conn=factory.return_value
            conn.getresponse.return_value.status=302
            with self.assertRaises(ValueError):ia._http("/api/tags")
            factory.assert_called_once_with("127.0.0.1",11434,timeout=5)
            conn.request.assert_called_once()
            conn.close.assert_called_once()
    def test_routes_allowlist(self):
        with patch("ia_local_demo.http.client.HTTPConnection") as factory:
            for path,body in (("/api/pull",{}),("https://external.test",None),("/api/tags",{}),("/api/generate",None)):
                with self.assertRaises(ValueError):ia._http(path,body)
            factory.assert_not_called()
    def test_bounded_response(self):
        with patch("ia_local_demo.http.client.HTTPConnection") as factory:
            res=factory.return_value.getresponse.return_value
            res.status=200
            res.read.return_value=b"x"*(ia.MAX_BYTES+1)
            with self.assertRaises(ValueError):ia._http("/api/tags")
            res.read.assert_called_once_with(ia.MAX_BYTES+1)
if __name__=="__main__":unittest.main()
