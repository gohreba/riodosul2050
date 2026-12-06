import unittest
from unittest.mock import patch
from io import BytesIO
from openpyxl import load_workbook
from catalogo import PRODUCTS, DATA_REQUESTS, MEETINGS
from storage import fresh,dumps,loads,tasks_progress,github_save,github_load
from exportacao import workbook,product_report,visit_report,printable
class CoreTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(sum(p['hours'] for p in PRODUCTS),250)
        self.assertEqual(sum(p['value'] for p in PRODUCTS),100000)
        ids=[t['id'] for p in PRODUCTS for t in p['tasks']]; self.assertEqual(len(ids),40); self.assertEqual(len(ids),len(set(ids)))
        self.assertTrue(all(i in {d[0] for d in DATA_REQUESTS} for m in MEETINGS for i in m['requests']))
    def test_progress(self):
        s=fresh(); s['tasks']['D1.01']={'status':'Concluído','checks':[0,1,2]}; s['tasks']['D1.02']={'status':'Não aplicável','checks':[]}
        self.assertEqual(tasks_progress(s,'D1'),(1,5,1,.2)); self.assertEqual(loads(dumps(s)),s)
    def test_invalid_backup(self):
        with self.assertRaises(ValueError): loads(b'{"schema": 100}')
    def test_excel(self):
        s=fresh(); s['tasks']['D1.01']={'status':'Em andamento','notes':'=1+2'}
        w=load_workbook(BytesIO(workbook(s))); self.assertEqual(w['Atividades'].max_row,41); self.assertEqual(w['Reuniões'].max_row,12); self.assertEqual(w['Atividades']['G2'].value,"'=1+2")
    def test_print(self):
        s=fresh(); s['tasks']['D1.01']={'notes':'<script>alert(1)</script>'}; html=printable(product_report(s,PRODUCTS[0])); self.assertIn('&lt;script&gt;',html); self.assertNotIn('<script>',html)
        v=dict(id='V01',title='Visita',start='2026-12-07',end='2026-12-10',objective='Teste'); self.assertIn('Fazenda',visit_report(s,v,MEETINGS))
    @patch('storage.github_request')
    def test_remote_conflict(self,req):
        req.side_effect=[{'private':True,'visibility':'private'},{'sha':'new'}]
        with self.assertRaisesRegex(RuntimeError,'Conflito'): github_save({},fresh(),'old')
    @patch('storage.github_request')
    def test_public_denied(self,req):
        req.return_value={'private':False,'visibility':'public'}
        with self.assertRaises(ValueError): github_load({})
    @patch('storage.github_request')
    def test_remote_save(self,req):
        req.side_effect=[{'private':True,'visibility':'private'},None,{'content':{'sha':'abc'}}]
        self.assertEqual(github_save({'repo':'user/private','token':'placeholder'},fresh(),None),'abc')
if __name__=='__main__': unittest.main()
