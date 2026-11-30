import copy,json,os,unittest
from unittest.mock import patch,AsyncMock
from fastapi.testclient import TestClient
from pydantic import ValidationError
from app import app,DEMO
from schema import Answer
import httpx

class Tests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app)
    def test_demo(self):
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(self.client.get('/api/demo').json()['ui']['controls'][0]['default'],30)
    def test_no_key(self):
        with patch.dict(os.environ,{'DEEPSEEK_API_KEY':''}):
            self.assertEqual(self.client.post('/api/chat',json={'messages':[{'role':'user','content':'test'}]}).status_code,503)
    def test_invalid_expression(self):
        raw=DEMO.model_dump();raw['ui']['metrics'][0]['expr']={'op':'eval','args':[1,2]}
        with self.assertRaises(ValidationError): Answer.model_validate(raw)
    def test_mock_api(self):
        for invalid in (False,True):
            raw=DEMO.model_dump()
            if invalid: raw['ui']['metrics'][0]['expr']={'ref':'bad'}
            response=httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':json.dumps(raw)}}]},request=httpx.Request('POST','https://api.deepseek.com/chat/completions'))
            with patch.dict(os.environ,{'DEEPSEEK_API_KEY':'mock','DEEPSEEK_MODEL':'deepseek-flash'}),patch('app.httpx.AsyncClient.post',new_callable=AsyncMock,return_value=response) as post:
                res=self.client.post('/api/chat',json={'messages':[{'role':'user','content':'养老金测算'}]})
                self.assertEqual(res.status_code,200)
                self.assertEqual(post.call_args.kwargs['json']['model'],'deepseek-flash')
                self.assertEqual(res.json()['ui'] is None,invalid)
if __name__=='__main__': unittest.main()
